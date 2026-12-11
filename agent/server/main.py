from __future__ import annotations

import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__
from .config import AppConfig, load_config
from .context import ContextManager
from .core_client import JsonLinesAdapter
from .db import Database, DbError
from .db.clock import iso, utc_now
from .db.entity import MessageEntity, NotebookEntryEntity, SessionEntity
from .llm_proxy import LlmProxy
from .loader import CourseLoadError, load_courses
from .models import MASTERY_ORDER
from .settings import SettingsError, SettingsService
from .tools import ToolBox, ToolError


logger = logging.getLogger("studium")

SYSTEM_FILES = ("role.md", "teaching.md", "grading.md", "guards.md", "language.md")

MASTERY_LABEL = {
    "untouched": "未开始",
    "heard": "已讲解",
    "solve": "能解题",
    "prove": "能证明",
    "transfer": "能迁移",
}


class RevalidatingStaticFiles(StaticFiles):
    """静态资源每次都向服务器核对版本，避免浏览器凭启发式缓存长期使用旧文件。"""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


class ChatRequest(BaseModel):
    session_id: str
    text: str


class SettingsUpdate(BaseModel):
    api_key: str | None = None
    model: str | None = None
    base_url: str | None = None
    price_in: float | None = None
    price_out: float | None = None
    clear_api_key: bool = False


class NotebookWrite(BaseModel):
    course_id: str | None = None
    concept_id: str | None = None
    session_id: str | None = None
    title: str | None = None
    body: str | None = None


class SessionUpdate(BaseModel):
    title: str


def _sse(event: dict) -> str:
    return "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"


def _session_json(
    session: SessionEntity,
    message_count: int = 0,
    title: str | None = None,
    turn_count: int = 0,
) -> dict:
    return {
        "id": session.id,
        "course_id": session.course_id,
        "title": title or session.title,
        "message_count": message_count,
        "turn_count": turn_count,
        "active_summary_message_id": session.active_summary_message_id,
        "started_at": iso(session.started_at),
    }


def _session_title(session: SessionEntity, preview: str | None, indexes: dict) -> str:
    index = indexes.get(session.course_id)
    default = index.meta.title if index else None
    if preview and session.title in (None, "", default):
        return _title_from_text(preview)
    return session.title or session.id


def _notebook_json(entry: NotebookEntryEntity, with_body: bool = False) -> dict:
    body = entry.body or ""
    first = next((line.strip() for line in body.splitlines() if line.strip()), "")
    data = {
        "id": entry.id,
        "course_id": entry.course_id,
        "concept_id": entry.concept_id,
        "title": entry.title or "",
        "excerpt": first[:120],
        "chars": len(body),
        "created_at": iso(entry.created_at),
        "updated_at": iso(entry.updated_at),
    }
    if with_body:
        data["body"] = body
    return data


def _title_from_text(text: str, limit: int = 24) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[:limit] + "…"


def _tool_args(call: dict) -> dict:
    function = call.get("function") or {}
    raw = function.get("arguments")
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


async def _dispose_adapter(state, session_id: str, adapter) -> None:
    if state.adapters.get(session_id) is adapter:
        state.adapters.pop(session_id, None)
    await adapter.terminate()


def _tool_failed(content: str) -> bool:
    try:
        value = json.loads(content or "{}")
    except (TypeError, ValueError):
        return False
    return isinstance(value, dict) and "error" in value


def _close_open_calls(db, session_id: str, open_calls: dict[str, dict]) -> None:
    for call_id, call in open_calls.items():
        function = call.get("function") or {}
        content = json.dumps(
            {"error": {"code": "ABORTED", "message": "回合被中止，工具未执行"}},
            ensure_ascii=False,
        )
        db.transcript.append(
            session_id,
            "tool",
            content,
            {"role": "tool", "tool_call_id": call_id, "content": content},
            tool_name=function.get("name"),
            tool_args=_tool_args(call),
            tool_call_id=call_id,
        )


def _clip(text: str | None, limit: int = 4000) -> tuple[str, bool]:
    value = text or ""
    if len(value) <= limit:
        return value, False
    return value[:limit], True


def _turns(rows: list[MessageEntity]) -> list[dict]:
    turns: list[dict] = []
    current: dict | None = None
    for row in rows:
        if row.role == "user":
            turns.append(
                {
                    "role": "user",
                    "content": row.content,
                    "segments": [],
                    "created_at": iso(row.created_at),
                }
            )
            current = None
        elif row.role == "assistant":
            if current is None:
                current = {
                    "role": "assistant",
                    "content": "",
                    "segments": [],
                    "created_at": iso(row.created_at),
                }
                turns.append(current)
            text = (row.content or "").strip()
            reasoning = (row.payload.get("reasoning") or "").strip()
            if reasoning:
                current["segments"].append({"type": "reasoning", "content": reasoning})
            if text:
                current["segments"].append({"type": "text", "content": row.content})
                current["content"] = f"{current['content']}\n\n{row.content}".strip()
            for call in row.payload.get("tool_calls") or []:
                function = call.get("function") or {}
                current["segments"].append(
                    {
                        "type": "tool",
                        "id": call.get("id"),
                        "name": function.get("name") or "",
                        "args": _tool_args(call),
                        "status": "running",
                    }
                )
        elif row.role == "tool":
            for turn in reversed(turns):
                match = next(
                    (
                        segment
                        for segment in reversed(turn["segments"])
                        if segment["type"] == "tool" and segment["id"] == row.tool_call_id
                    ),
                    None,
                )
                if match is not None:
                    match["status"] = "error" if _tool_failed(row.content) else "ok"
                    clipped, truncated = _clip(row.content)
                    match["result"] = clipped
                    match["result_truncated"] = truncated
                    break
    return turns


def _system_prompt(web_root: Path) -> str:
    parts = []
    for name in SYSTEM_FILES:
        parts.append((web_root.parent / "server" / "prompts" / name).read_text(encoding="utf-8"))
    return "\n\n".join(parts)


def create_app(config: AppConfig | None = None) -> FastAPI:
    app_config = config or load_config()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        indexes = load_courses(app_config.courses_dir)
        db = Database(app_config.database)
        report = db.migrate()
        logger.info("database ready: %s %s", app_config.database.endpoint, report.summary())
        settings = SettingsService(db, app_config)
        proxy = LlmProxy(settings, db)
        toolbox = ToolBox(indexes, db, proxy, app_config.tool_result_chars)
        context = ContextManager(db, proxy, app_config.context_budget)
        app.state.config = app_config
        app.state.indexes = indexes
        app.state.db = db
        app.state.settings = settings
        app.state.proxy = proxy
        app.state.toolbox = toolbox
        app.state.context = context
        app.state.system = _system_prompt(app_config.web_dir)
        app.state.adapters = {}
        app.state.locks = {}
        try:
            yield
        finally:
            for adapter in list(app.state.adapters.values()):
                await adapter.close()
            db.close()

    app = FastAPI(title="studium", version=__version__, lifespan=lifespan)

    @app.post("/v1/chat/completions")
    async def model_proxy(request: Request):
        return await request.app.state.proxy.chat_completions(request)

    @app.get("/api/courses")
    async def courses(request: Request):
        return {
            "courses": [
                {
                    "id": index.meta.id,
                    "title": index.meta.title,
                    "status": index.meta.status,
                    "domain": index.meta.domain,
                }
                for index in request.app.state.indexes.values()
            ]
        }

    @app.get("/api/courses/{course_id}/outline")
    async def outline(course_id: str, request: Request):
        index = request.app.state.indexes.get(course_id)
        if not index:
            raise HTTPException(404, "course not found")
        mastery = await asyncio.to_thread(request.app.state.db.progress.mastery_map, course_id)
        return {
            "course_id": course_id,
            "title": index.meta.title,
            "status": index.meta.status,
            "modules": [
                {
                    "id": module.id,
                    "title": module.title,
                    "concepts": [
                        {
                            "id": concept_id,
                            "name": index.concepts[concept_id].name,
                            "state": mastery[concept_id].state if concept_id in mastery else "untouched",
                        }
                        for concept_id in module.concepts
                    ],
                }
                for module in index.modules
            ],
        }

    @app.get("/api/courses/{course_id}/concepts/{concept_id}")
    async def concept_detail(course_id: str, concept_id: str, request: Request):
        index = request.app.state.indexes.get(course_id)
        if not index:
            raise HTTPException(404, "course not found")
        concept = index.concepts.get(concept_id)
        if not concept:
            raise HTTPException(404, "concept not found")
        body, truncated, omitted = concept.section_text(20000)
        return {
            "id": concept.id,
            "name": concept.name,
            "name_en": concept.name_en,
            "body": body,
            "sources": [source.to_dict() for source in concept.sources],
            "truncated": truncated,
            "omitted_sections": omitted,
        }

    @app.post("/api/courses/{course_id}/concepts/{concept_id}/mastery/reset")
    async def reset_mastery(course_id: str, concept_id: str, payload: dict, request: Request):
        state = request.app.state
        index = state.indexes.get(course_id)
        if not index:
            raise HTTPException(404, "course not found")
        concept = index.concepts.get(concept_id)
        if not concept:
            raise HTTPException(404, "concept not found")
        target = str(payload.get("state") or "untouched")
        if target not in MASTERY_ORDER:
            raise HTTPException(400, "unknown mastery state")
        progress = state.db.progress
        current = await asyncio.to_thread(progress.mastery_state, course_id, concept_id)
        if MASTERY_ORDER.index(target) >= MASTERY_ORDER.index(current):
            raise HTTPException(400, "只能回退到比当前更低的状态")
        reason = str(payload.get("reason") or "").strip()
        evidence = {
            "source": "student",
            "reset_from": current,
            "reason": reason or "学生认为还没有完全掌握",
            "reset_at": iso(utc_now()),
        }
        record = await asyncio.to_thread(progress.set_mastery, course_id, concept_id, target, evidence)
        note = f"学生把「{concept.name}」的掌握状态从{MASTERY_LABEL[current]}回退到{MASTERY_LABEL[target]}。"
        if reason:
            note += f"学生给的理由：{reason}。"
        note += "回退之前的作答记录不再作为升级证据，需要重新做题。"
        await asyncio.to_thread(progress.add_note, None, course_id, note)
        return {
            "concept_id": concept_id,
            "state": record.state,
            "previous": current,
            "reset_at": evidence["reset_at"],
        }

    @app.get("/api/sessions")
    async def list_sessions(request: Request, course_id: str | None = None):
        state = request.app.state
        sessions = await asyncio.to_thread(state.db.sessions.find_all, course_id)
        counts = await asyncio.to_thread(state.db.transcript.counts)
        turns = await asyncio.to_thread(state.db.transcript.turn_counts)
        previews = await asyncio.to_thread(state.db.transcript.previews)
        return {
            "sessions": [
                _session_json(
                    item,
                    counts.get(item.id, 0),
                    _session_title(item, previews.get(item.id), state.indexes),
                    turns.get(item.id, 0),
                )
                for item in sessions
            ]
        }

    @app.post("/api/sessions")
    async def create_session(payload: dict, request: Request):
        course_id = payload.get("course_id")
        if course_id not in request.app.state.indexes:
            raise HTTPException(404, "course not found")
        session_id = uuid.uuid4().hex[:16]
        title = payload.get("title") or request.app.state.indexes[course_id].meta.title
        session = await asyncio.to_thread(request.app.state.db.sessions.create, session_id, course_id, title)
        return _session_json(session)

    @app.patch("/api/sessions/{session_id}")
    async def rename_session(session_id: str, payload: SessionUpdate, request: Request):
        state = request.app.state
        title = payload.title.strip()
        if not title:
            raise HTTPException(400, "标题不能为空")
        session = await asyncio.to_thread(state.db.sessions.get, session_id)
        if not session:
            raise HTTPException(404, "session not found")
        await asyncio.to_thread(state.db.sessions.rename, session_id, title[:80])
        updated = await asyncio.to_thread(state.db.sessions.get, session_id)
        counts = await asyncio.to_thread(state.db.transcript.counts, [session_id])
        turns = await asyncio.to_thread(state.db.transcript.turn_counts, [session_id])
        return _session_json(updated, counts.get(session_id, 0), updated.title, turns.get(session_id, 0))

    @app.get("/api/sessions/{session_id}/messages")
    async def session_messages(session_id: str, request: Request):
        state = request.app.state
        session = await asyncio.to_thread(state.db.sessions.get, session_id)
        if not session:
            raise HTTPException(404, "session not found")
        rows = await asyncio.to_thread(state.db.transcript.history, session_id)
        messages = _turns([item for item in rows if item.role in {"user", "assistant", "tool"}])
        counts = await asyncio.to_thread(state.db.transcript.counts, [session_id])
        turns = await asyncio.to_thread(state.db.transcript.turn_counts, [session_id])
        previews = await asyncio.to_thread(state.db.transcript.previews, [session_id])
        title = _session_title(session, previews.get(session_id), state.indexes)
        return {
            "session": _session_json(session, counts.get(session_id, 0), title, turns.get(session_id, 0)),
            "messages": messages,
        }

    @app.get("/api/costs")
    async def costs(request: Request):
        return await asyncio.to_thread(request.app.state.db.billing.summary)

    @app.get("/api/notebook")
    async def notebook_list(
        request: Request,
        course_id: str | None = None,
        concept_id: str | None = None,
        limit: int = 50,
    ):
        state = request.app.state
        course = (course_id or "").strip() or next(iter(state.indexes), None)
        if not course or course not in state.indexes:
            raise HTTPException(404, "course not found")
        concept = (concept_id or "").strip() or None
        if concept is not None and concept not in state.indexes[course].concepts:
            raise HTTPException(404, "concept not found")
        entries = await asyncio.to_thread(
            state.db.notebook.list, course, concept, min(max(limit, 1), 200)
        )
        return {"course_id": course, "concept_id": concept, "entries": [_notebook_json(item) for item in entries]}

    @app.get("/api/notebook/{entry_id}")
    async def notebook_get(entry_id: int, request: Request):
        entry = await asyncio.to_thread(request.app.state.db.notebook.get, entry_id)
        if not entry:
            raise HTTPException(404, "entry not found")
        return _notebook_json(entry, with_body=True)

    @app.post("/api/notebook")
    async def notebook_create(payload: NotebookWrite, request: Request):
        state = request.app.state
        course = (payload.course_id or "").strip() or next(iter(state.indexes), None)
        if not course or course not in state.indexes:
            raise HTTPException(404, "course not found")
        concept = (payload.concept_id or "").strip() or None
        if concept is not None and concept not in state.indexes[course].concepts:
            raise HTTPException(400, "concept not found")
        session_id = (payload.session_id or "").strip() or None
        if session_id is not None:
            session = await asyncio.to_thread(state.db.sessions.get, session_id)
            if not session:
                raise HTTPException(400, "session not found")
        title = (payload.title or "").strip()[:160]
        body = payload.body or ""
        entry = await asyncio.to_thread(
            state.db.notebook.create, course, concept, session_id, title, body
        )
        return _notebook_json(entry, with_body=True)

    @app.patch("/api/notebook/{entry_id}")
    async def notebook_update(entry_id: int, payload: NotebookWrite, request: Request):
        state = request.app.state
        current = await asyncio.to_thread(state.db.notebook.get, entry_id)
        if not current:
            raise HTTPException(404, "entry not found")
        title = current.title if payload.title is None else payload.title.strip()[:160]
        body = current.body if payload.body is None else payload.body
        entry = await asyncio.to_thread(state.db.notebook.update, entry_id, title, body)
        if entry is None:
            raise HTTPException(404, "entry not found")
        return _notebook_json(entry, with_body=True)

    @app.delete("/api/notebook/{entry_id}")
    async def notebook_delete(entry_id: int, request: Request):
        deleted = await asyncio.to_thread(request.app.state.db.notebook.delete, entry_id)
        if not deleted:
            raise HTTPException(404, "entry not found")
        return {"deleted": True, "id": entry_id}

    @app.delete("/api/sessions/{session_id}")
    async def delete_session(session_id: str, request: Request):
        state = request.app.state
        session = await asyncio.to_thread(state.db.sessions.get, session_id)
        if not session:
            raise HTTPException(404, "session not found")
        adapter = state.adapters.get(session_id)
        if adapter:
            await adapter.terminate()
            state.adapters.pop(session_id, None)
        lock = state.locks.setdefault(session_id, asyncio.Lock())
        async with lock:
            deleted = await asyncio.to_thread(state.db.sessions.delete, session_id)
        return {"deleted": deleted, "session_id": session_id}

    @app.post("/api/sessions/{session_id}/stop")
    async def stop(session_id: str, request: Request):
        adapter = request.app.state.adapters.get(session_id)
        if not adapter:
            return {"stopped": False}
        await adapter.terminate()
        request.app.state.adapters.pop(session_id, None)
        return {"stopped": True}

    @app.post("/api/chat/stream")
    async def chat_stream(payload: ChatRequest, request: Request):
        state = request.app.state
        session = await asyncio.to_thread(state.db.sessions.get, payload.session_id)
        if not session:
            raise HTTPException(404, "session not found")
        if not payload.text.strip():
            raise HTTPException(400, "empty message")
        settings = await asyncio.to_thread(state.settings.resolve)
        if not settings.configured:
            raise HTTPException(503, "模型密钥未配置，请在前端设置面板填写")

        lock = state.locks.setdefault(payload.session_id, asyncio.Lock())
        async with lock:
            history = await state.context.prepare(payload.session_id)
            user_payload = {"role": "user", "content": payload.text}
            await asyncio.to_thread(
                state.db.transcript.append, payload.session_id, "user", payload.text, user_payload
            )
            if session.title in (None, "", state.indexes[session.course_id].meta.title):
                await asyncio.to_thread(
                    state.db.sessions.rename, payload.session_id, _title_from_text(payload.text)
                )
            adapter = JsonLinesAdapter(
                config=state.config,
                session_id=payload.session_id,
                system=state.system,
                tools=state.toolbox.schemas(),
                history=history,
                model=settings.model,
            )
            await adapter.start()
            state.adapters[payload.session_id] = adapter

            async def event_stream():
                text_buffer: list[str] = []
                reasoning_buffer: list[str] = []
                calls: list[dict] = []
                open_calls: dict[str, dict] = {}
                assistant_message_id: int | None = None
                finished = False
                try:
                    await adapter.send_user(payload.text)
                    while not finished:
                        event = await adapter.next_event()
                        event_type = event["type"]
                        if event_type == "text_delta":
                            text_buffer.append(event.get("content", ""))
                            yield _sse(event)
                        elif event_type == "reasoning_delta":
                            reasoning_buffer.append(event.get("content", ""))
                            yield _sse(event)
                        elif event_type == "tool_call":
                            call = {
                                "id": event["id"],
                                "type": "function",
                                "function": {
                                    "name": event["name"],
                                    "arguments": json.dumps(event.get("args") or {}, ensure_ascii=False),
                                },
                            }
                            calls.append(call)
                            open_calls[event["id"]] = call
                            content = "".join(text_buffer)
                            payload_data = {
                                "role": "assistant",
                                "content": content,
                                "reasoning": "".join(reasoning_buffer),
                                "tool_calls": calls,
                            }
                            if assistant_message_id is None:
                                assistant_message_id = await asyncio.to_thread(
                                    state.db.transcript.append,
                                    payload.session_id,
                                    "assistant",
                                    content,
                                    payload_data,
                                )
                            else:
                                await asyncio.to_thread(
                                    state.db.transcript.update, assistant_message_id, content, payload_data
                                )
                            yield _sse({**event, "phase": "start", "is_error": False})
                            try:
                                result = await state.toolbox.dispatch(
                                    event["name"], event.get("args") or {}, payload.session_id
                                )
                                result_content = json.dumps(result, ensure_ascii=False)
                                is_error = False
                            except ToolError as exc:
                                result_content = json.dumps(
                                    {"error": {"code": exc.code, "message": exc.message}}, ensure_ascii=False
                                )
                                is_error = True
                            except Exception as exc:
                                logger.exception("tool execution failed")
                                result_content = json.dumps(
                                    {"error": {"code": "TOOL_EXCEPTION", "message": str(exc)}}, ensure_ascii=False
                                )
                                is_error = True
                            await adapter.send_tool_result(event["id"], result_content, is_error)
                            await asyncio.to_thread(
                                state.db.transcript.append,
                                payload.session_id,
                                "tool",
                                result_content,
                                {"role": "tool", "tool_call_id": event["id"], "content": result_content},
                                tool_name=event["name"],
                                tool_args=event.get("args") or {},
                                tool_call_id=event["id"],
                            )
                            open_calls.pop(event["id"], None)
                            preview, truncated = _clip(result_content)
                            yield _sse(
                                {
                                    **event,
                                    "phase": "end",
                                    "is_error": is_error,
                                    "result": preview,
                                    "result_truncated": truncated,
                                }
                            )
                        elif event_type == "step":
                            content = "".join(text_buffer)
                            if assistant_message_id is not None:
                                await asyncio.to_thread(
                                    state.db.transcript.update,
                                    assistant_message_id,
                                    content,
                                    {
                                        "role": "assistant",
                                        "content": content,
                                        "reasoning": "".join(reasoning_buffer),
                                        "tool_calls": calls,
                                    },
                                )
                            text_buffer = []
                            reasoning_buffer = []
                            calls = []
                            assistant_message_id = None
                            yield _sse(event)
                        elif event_type == "done":
                            content = "".join(text_buffer)
                            if assistant_message_id is not None:
                                await asyncio.to_thread(
                                    state.db.transcript.update,
                                    assistant_message_id,
                                    content,
                                    {
                                        "role": "assistant",
                                        "content": content,
                                        "reasoning": "".join(reasoning_buffer),
                                        "tool_calls": calls,
                                    },
                                )
                            elif content:
                                await asyncio.to_thread(
                                    state.db.transcript.append,
                                    payload.session_id,
                                    "assistant",
                                    content,
                                    {"role": "assistant", "content": content},
                                )
                            finished = True
                            yield _sse(event)
                        elif event_type == "terminated":
                            finished = True
                            yield _sse({"type": "done", "reason": "aborted"})
                        elif event_type == "error":
                            finished = True
                            detail = event.get("message", "core error")
                            tail = adapter.stderr_tail()
                            if tail:
                                logger.error("core stderr: %s", tail)
                            yield _sse({"type": "error", "message": detail})
                        else:
                            yield _sse(event)
                except Exception as exc:
                    logger.exception("chat stream failed")
                    yield _sse({"type": "error", "message": str(exc)})
                finally:
                    await asyncio.to_thread(_close_open_calls, state.db, payload.session_id, open_calls)
                    await _dispose_adapter(state, payload.session_id, adapter)

            return StreamingResponse(
                event_stream(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

    @app.get("/health")
    async def health(request: Request):
        current = await asyncio.to_thread(request.app.state.settings.resolve)
        try:
            database = await asyncio.to_thread(request.app.state.db.health)
        except DbError as exc:
            database = {"ok": False, "error": str(exc)}
        return {
            "ok": bool(database.get("ok")),
            "version": __version__,
            "courses": list(request.app.state.indexes),
            "llm_configured": current.configured,
            "llm_key_source": current.source,
            "database": database,
        }

    @app.get("/api/settings")
    async def read_settings(request: Request):
        return await asyncio.to_thread(request.app.state.settings.public_view)

    @app.put("/api/settings")
    async def write_settings(payload: SettingsUpdate, request: Request):
        try:
            return await asyncio.to_thread(
                request.app.state.settings.update,
                api_key=payload.api_key,
                model=payload.model,
                base_url=payload.base_url,
                price_in=payload.price_in,
                price_out=payload.price_out,
                clear_api_key=payload.clear_api_key,
            )
        except SettingsError as exc:
            return PlainTextResponse(str(exc), status_code=400)

    if app_config.web_dir.exists():
        @app.get("/")
        async def index():
            response = FileResponse(app_config.web_dir / "index.html")
            response.headers["Cache-Control"] = "no-cache"
            return response

        app.mount("/assets", RevalidatingStaticFiles(directory=app_config.web_dir), name="assets")
    return app


app = create_app()


def run() -> None:
    import uvicorn

    config = load_config()
    uvicorn.run("server.main:app", host=config.host, port=config.port, reload=False)
