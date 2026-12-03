from __future__ import annotations

import json
from typing import Callable

from openai import OpenAI


class ProtocolViolation(RuntimeError):
    pass


class CoreLoop:
    def __init__(
        self,
        start: dict,
        emit: Callable[[dict], None],
        read_event: Callable[[], dict],
    ):
        self.start = start
        self.emit = emit
        self.read_event = read_event
        self.messages: list[dict] = []
        self.client = OpenAI(
            api_key=start.get("api_key") or "local",
            base_url=start["base_url"],
            default_headers={
                "X-Session-Id": start["session_id"],
                "X-Purpose": "chat",
            },
        )
        self.tools = start.get("tools") or []
        self.max_steps = int(start.get("max_steps", 40))
        self.model = start.get("model") or "deepseek-chat"

    def run(self) -> None:
        self.messages = [{"role": "system", "content": self.start.get("system", "")}]
        self.messages.extend(self.start.get("messages") or [])
        while True:
            event = self.read_event()
            if event["type"] == "shutdown":
                return
            if event["type"] != "user":
                raise ProtocolViolation(f"expected user or shutdown, got {event['type']}")
            self.messages.append({"role": "user", "content": event["content"]})
            self._run_turn()

    def _run_turn(self) -> None:
        step = 0
        total_prompt = 0
        total_completion = 0
        while True:
            if step >= self.max_steps:
                self.emit({"type": "done", "reason": "max_steps", "usage": {"prompt": total_prompt, "completion": total_completion}})
                return
            step += 1
            try:
                completion = self._stream_model()
            except Exception as exc:
                self.emit({"type": "error", "message": str(exc)})
                self.emit({"type": "done", "reason": "error", "usage": {"prompt": total_prompt, "completion": total_completion}})
                return
            total_prompt += completion["prompt_tokens"]
            total_completion += completion["completion_tokens"]
            assistant = {"role": "assistant", "content": completion["content"] or None}
            if completion["tool_calls"]:
                assistant["tool_calls"] = [
                    {
                        "id": call["id"],
                        "type": "function",
                        "function": {"name": call["name"], "arguments": call["arguments"]},
                    }
                    for call in completion["tool_calls"]
                ]
            self.messages.append(assistant)
            if not completion["tool_calls"]:
                self.emit(
                    {
                        "type": "done",
                        "reason": "stop",
                        "usage": {"prompt": total_prompt, "completion": total_completion},
                    }
                )
                return
            for call in completion["tool_calls"]:
                try:
                    args = json.loads(call["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = None
                self.emit(
                    {
                        "type": "tool_call",
                        "id": call["id"],
                        "name": call["name"],
                        "args": args if isinstance(args, dict) else {},
                    }
                )
            results: dict[str, dict] = {}
            while len(results) < len(completion["tool_calls"]):
                event = self.read_event()
                if event["type"] == "abort":
                    self.emit(
                        {
                            "type": "done",
                            "reason": "aborted",
                            "usage": {"prompt": total_prompt, "completion": total_completion},
                        }
                    )
                    return
                if event["type"] != "tool_result":
                    raise ProtocolViolation(f"expected tool_result, got {event['type']}")
                results[event["id"]] = event
            for call in completion["tool_calls"]:
                result = results[call["id"]]
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": result.get("content", ""),
                    }
                )
            self.emit({"type": "step", "index": step})

    def _stream_model(self) -> dict:
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
            tools=self.tools or None,
            tool_choice="auto" if self.tools else None,
            stream=True,
            stream_options={"include_usage": True},
        )
        content_parts: list[str] = []
        calls: dict[int, dict] = {}
        prompt_tokens = 0
        completion_tokens = 0
        for chunk in stream:
            if getattr(chunk, "usage", None):
                prompt_tokens = int(getattr(chunk.usage, "prompt_tokens", 0) or 0)
                completion_tokens = int(getattr(chunk.usage, "completion_tokens", 0) or 0)
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            reasoning = getattr(delta, "reasoning_content", None)
            if reasoning:
                self.emit({"type": "reasoning_delta", "content": reasoning})
            if delta.content:
                content_parts.append(delta.content)
                self.emit({"type": "text_delta", "content": delta.content})
            for tool_delta in getattr(delta, "tool_calls", None) or []:
                index = tool_delta.index
                slot = calls.setdefault(
                    index,
                    {"id": tool_delta.id or f"call-{index}", "name": "", "arguments": ""},
                )
                if tool_delta.id:
                    slot["id"] = tool_delta.id
                if tool_delta.function:
                    if tool_delta.function.name:
                        slot["name"] += tool_delta.function.name
                    if tool_delta.function.arguments:
                        slot["arguments"] += tool_delta.function.arguments
        return {
            "content": "".join(content_parts),
            "tool_calls": [calls[index] for index in sorted(calls)],
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        }
