from __future__ import annotations

import asyncio
import json

from .db import Database
from .db.entity import MessageEntity, SessionEntity
from .llm_proxy import LlmProxy


SUMMARY_SYSTEM = """你是课程学习助手的历史压缩器。把给出的对话压缩成四段，每段都必须有内容：
1. 已讲概念与来源
2. 学生已完成的作答与常见错误
3. 当前学习卡点
4. 尚未完成的学生请求
只保留有事实依据的内容，不补充新结论。输出纯文本，不超过八百字。"""


def estimate_tokens(messages: list[dict]) -> int:
    total = 0
    for message in messages:
        content = message.get("content") or ""
        total += len(str(content)) // 2 + 8
        for call in message.get("tool_calls") or []:
            total += len(json.dumps(call, ensure_ascii=False)) // 3
    return total


class ContextManager:
    def __init__(self, db: Database, proxy: LlmProxy, budget_tokens: int = 48000, keep_messages: int = 16):
        self.db = db
        self.proxy = proxy
        self.budget_tokens = budget_tokens
        self.keep_messages = keep_messages

    def _stored(self, session_id: str) -> tuple[SessionEntity, list[MessageEntity]]:
        session = self.db.sessions.get(session_id)
        if not session:
            raise KeyError(f"session not found: {session_id}")
        active = session.active_summary_message_id or 0
        return session, self.db.transcript.history(session_id, after_id=active)

    def _payload_to_message(self, item: MessageEntity) -> dict:
        payload = item.payload
        return {key: payload[key] for key in ("role", "content", "tool_calls", "tool_call_id", "name") if key in payload}

    async def prepare(self, session_id: str) -> list[dict]:
        session, messages = await asyncio.to_thread(self._stored, session_id)
        active_summary = session.active_summary_message_id
        converted: list[dict] = []
        if active_summary:
            summary_item = await asyncio.to_thread(self.db.transcript.get, active_summary)
            if summary_item:
                converted.append(
                    {
                        "role": "system",
                        "content": "以下是此前对话的结构化摘要，只作为事实背景：\n" + summary_item.content,
                    }
                )
        converted.extend(self._payload_to_message(item) for item in messages)
        if estimate_tokens(converted) <= self.budget_tokens:
            return converted
        return await self._summarize(session_id, converted)

    async def _summarize(self, session_id: str, messages: list[dict]) -> list[dict]:
        if len(messages) <= self.keep_messages:
            raise RuntimeError("context exceeds budget but there are too few messages to summarize")
        cutoff = len(messages) - self.keep_messages
        while cutoff > 0 and messages[cutoff].get("role") != "user":
            cutoff -= 1
        if cutoff <= 0:
            raise RuntimeError("cannot find a user turn boundary for summarization")
        older = messages[:cutoff]
        recent = messages[cutoff:]
        transcript = "\n\n".join(
            f"{item.get('role')}: {item.get('content', '')}" for item in older if item.get("content")
        )
        summary = await self.proxy.complete(
            [
                {"role": "system", "content": SUMMARY_SYSTEM},
                {"role": "user", "content": transcript[:60000]},
            ],
            purpose="summary",
            session_id=session_id,
        )
        payload = {"role": "system", "content": summary}
        message_id = await asyncio.to_thread(
            self.db.transcript.append, session_id, "summary", summary, payload
        )
        await asyncio.to_thread(self.db.transcript.activate_summary, session_id, message_id)
        return [{"role": "system", "content": "以下是此前对话的结构化摘要，只作为事实背景：\n" + summary}] + recent
