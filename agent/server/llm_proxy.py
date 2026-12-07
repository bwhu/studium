from __future__ import annotations

import asyncio
import json
import time
from typing import AsyncIterator

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from .db import Database
from .settings import LlmSettings, SettingsService


class LlmNotConfigured(RuntimeError):
    pass


def _usage(payload: dict | None) -> tuple[int, int, int, bool]:
    if not payload:
        return 0, 0, 0, True
    prompt = int(payload.get("prompt_tokens", 0))
    completion = int(payload.get("completion_tokens", 0))
    cached = int(payload.get("prompt_cache_hit_tokens", 0) or payload.get("cached_tokens", 0))
    return prompt, completion, cached, False


def _output_text(message: dict | None) -> str:
    if not message:
        return ""
    parts: list[str] = []
    content = message.get("content")
    if isinstance(content, str):
        parts.append(content)
    for call in message.get("tool_calls") or []:
        function = call.get("function") or {}
        parts.append(str(function.get("name") or ""))
        parts.append(str(function.get("arguments") or ""))
    return "".join(parts)


def _delta_text(delta: dict) -> str:
    parts: list[str] = []
    content = delta.get("content")
    if isinstance(content, str):
        parts.append(content)
    for call in delta.get("tool_calls") or []:
        function = call.get("function") or {}
        parts.append(str(function.get("name") or ""))
        parts.append(str(function.get("arguments") or ""))
    return "".join(parts)


class LlmProxy:
    def __init__(self, settings: SettingsService, db: Database):
        self.settings = settings
        self.db = db
        self.router = APIRouter()
        self.router.add_api_route("/v1/chat/completions", self.chat_completions, methods=["POST"])

    def resolve(self) -> LlmSettings:
        current = self.settings.resolve()
        if not current.configured:
            raise LlmNotConfigured("模型密钥未配置")
        return current

    async def resolve_async(self) -> LlmSettings:
        current = await asyncio.to_thread(self.settings.resolve)
        if not current.configured:
            raise LlmNotConfigured("模型密钥未配置")
        return current

    @staticmethod
    def _headers(llm: LlmSettings) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {llm.api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _upstream_url(llm: LlmSettings) -> str:
        return f"{llm.base_url.rstrip('/')}/chat/completions"

    def _record(
        self,
        llm: LlmSettings,
        session_id: str | None,
        request_id: str | None,
        purpose: str,
        model: str,
        usage: dict | None,
        payload: dict,
        output_text: str,
        latency_ms: int,
    ) -> None:
        prompt, completion, cached, estimated = _usage(usage)
        if estimated:
            prompt = max(1, len(json.dumps(payload.get("messages", []), ensure_ascii=False)) // 4)
            completion = len(output_text) // 2
        self.db.billing.record_call(
            session_id=session_id,
            request_id=request_id,
            purpose=purpose,
            model=model,
            prompt_tokens=prompt,
            completion_tokens=completion,
            cached_tokens=cached,
            unit_in=llm.price_in,
            unit_out=llm.price_out,
            estimated=estimated,
            latency_ms=latency_ms,
        )

    async def _record_async(
        self,
        llm: LlmSettings,
        session_id: str | None,
        request_id: str | None,
        purpose: str,
        model: str,
        usage: dict | None,
        payload: dict,
        output_text: str,
        latency_ms: int,
    ) -> None:
        await asyncio.to_thread(
            self._record, llm, session_id, request_id, purpose, model, usage, payload, output_text, latency_ms
        )

    async def chat_completions(self, request: Request):
        try:
            llm = await self.resolve_async()
        except LlmNotConfigured as exc:
            return JSONResponse({"error": {"code": "LLM_NOT_CONFIGURED", "message": str(exc)}}, status_code=503)
        headers = self._headers(llm)
        raw = await request.body()
        payload = json.loads(raw)
        payload["model"] = payload.get("model") or llm.model
        session_id = request.headers.get("x-session-id")
        purpose = request.headers.get("x-purpose", "chat")
        request_id = request.headers.get("x-request-id")
        started = time.monotonic()
        stream_requested = bool(payload.get("stream"))

        if not stream_requested:
            async with httpx.AsyncClient(timeout=None) as client:
                response = await client.post(self._upstream_url(llm), headers=headers, json=payload)
            latency = int((time.monotonic() - started) * 1000)
            if response.status_code >= 400:
                return Response(response.content, status_code=response.status_code, media_type="application/json")
            data = response.json()
            choices = data.get("choices") or []
            message = choices[0].get("message") if choices else None
            await self._record_async(
                llm,
                session_id,
                request_id,
                purpose,
                payload["model"],
                data.get("usage"),
                payload,
                _output_text(message),
                latency,
            )
            return JSONResponse(data)

        client = httpx.AsyncClient(timeout=None)
        upstream_request = client.build_request("POST", self._upstream_url(llm), headers=headers, json=payload)
        upstream = await client.send(upstream_request, stream=True)
        if upstream.status_code >= 400:
            body = await upstream.aread()
            await upstream.aclose()
            await client.aclose()
            return Response(body, status_code=upstream.status_code, media_type="application/json")

        async def relay() -> AsyncIterator[bytes]:
            usage: dict | None = None
            output_parts: list[str] = []
            buffer = b""
            try:
                async for chunk in upstream.aiter_bytes():
                    yield chunk
                    buffer += chunk
                    while b"\n" in buffer:
                        line, buffer = buffer.split(b"\n", 1)
                        line = line.strip()
                        if not line.startswith(b"data:"):
                            continue
                        data = line[5:].strip()
                        if data == b"[DONE]":
                            continue
                        try:
                            item = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        if item.get("usage"):
                            usage = item["usage"]
                        for choice in item.get("choices") or []:
                            output_parts.append(_delta_text(choice.get("delta") or {}))
            finally:
                await upstream.aclose()
                await client.aclose()
                latency = int((time.monotonic() - started) * 1000)
                await self._record_async(
                    llm,
                    session_id,
                    request_id,
                    purpose,
                    payload["model"],
                    usage,
                    payload,
                    "".join(output_parts),
                    latency,
                )

        return StreamingResponse(relay(), media_type="text/event-stream")

    async def complete(
        self,
        messages: list[dict],
        purpose: str,
        session_id: str | None = None,
        temperature: float = 0.1,
    ) -> str:
        llm = await self.resolve_async()
        payload = {
            "model": llm.model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        started = time.monotonic()
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(self._upstream_url(llm), headers=self._headers(llm), json=payload)
        latency = int((time.monotonic() - started) * 1000)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"] or ""
        await self._record_async(
            llm, session_id, None, purpose, payload["model"], data.get("usage"), payload, content, latency
        )
        return content
