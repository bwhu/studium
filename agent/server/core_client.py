from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Protocol

from .config import AppConfig
from .core_protocol import decode, encode


class CoreAdapter(Protocol):
    async def start(self) -> None: ...
    async def send_user(self, text: str) -> None: ...
    async def send_tool_result(self, call_id: str, content: str, is_error: bool = False) -> None: ...
    async def next_event(self) -> dict: ...
    async def terminate(self) -> None: ...
    async def shutdown(self) -> None: ...
    async def close(self) -> None: ...


class JsonLinesAdapter:
    def __init__(
        self,
        config: AppConfig,
        session_id: str,
        system: str,
        tools: list[dict],
        history: list[dict],
        model: str | None = None,
    ):
        self.config = config
        self.session_id = session_id
        self.system = system
        self.tools = tools
        self.history = history
        self.model = model or config.llm.model
        self.process: asyncio.subprocess.Process | None = None
        self._queue: asyncio.Queue[dict] = asyncio.Queue()
        self._stderr_lines: list[str] = []
        self._reader: asyncio.Task | None = None
        self._stderr: asyncio.Task | None = None
        self._closed = False

    async def start(self) -> None:
        command = list(self.config.core_command)
        if command and command[0] in {"python", "python3"}:
            command[0] = sys.executable
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.config.root)
        env["PYTHONUNBUFFERED"] = "1"
        self.process = await asyncio.create_subprocess_exec(
            *command,
            cwd=str(self.config.root),
            env=env,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        start_event = {
            "type": "start",
            "protocol_version": 1,
            "session_id": self.session_id,
            "system": self.system,
            "messages": self.history,
            "tools": self.tools,
            "model": self.model,
            "base_url": f"http://{self.config.proxy_host}:{self.config.proxy_port}/v1",
            "api_key": "local",
            "max_steps": self.config.max_steps,
        }
        await self._send(start_event)
        self._reader = asyncio.create_task(self._read_stdout())
        self._stderr = asyncio.create_task(self._read_stderr())

    async def _send(self, event: dict) -> None:
        if not self.process or not self.process.stdin:
            raise RuntimeError("core process is not running")
        self.process.stdin.write(encode(event).encode("utf-8"))
        await self.process.stdin.drain()

    async def send_user(self, text: str) -> None:
        await self._send({"type": "user", "content": text})

    async def send_tool_result(self, call_id: str, content: str, is_error: bool = False) -> None:
        await self._send({"type": "tool_result", "id": call_id, "content": content, "is_error": is_error})

    async def next_event(self) -> dict:
        if self._closed and self._queue.empty():
            raise RuntimeError("core process has been terminated")
        try:
            return await asyncio.wait_for(self._queue.get(), timeout=self.config.idle_timeout)
        except asyncio.TimeoutError as exc:
            raise TimeoutError(f"core produced no event for {self.config.idle_timeout:g}s") from exc

    async def terminate(self) -> None:
        self._closed = True
        await self._queue.put({"type": "terminated"})
        if self.process and self.process.returncode is None:
            self.process.kill()
            await self.process.wait()
        await self._cancel_readers()

    async def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            await self._send({"type": "shutdown"})
        except Exception:
            pass
        if self.process:
            try:
                await asyncio.wait_for(self.process.wait(), timeout=5)
            except asyncio.TimeoutError:
                self.process.kill()
                await self.process.wait()

    async def close(self) -> None:
        await self.shutdown()
        await self._cancel_readers()
        if self.process and self.process.returncode is None:
            self.process.kill()
            await self.process.wait()

    async def _cancel_readers(self) -> None:
        for task in (self._reader, self._stderr):
            if task:
                task.cancel()
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass
        self._reader = None
        self._stderr = None

    async def _read_stdout(self) -> None:
        assert self.process and self.process.stdout
        while True:
            line = await self.process.stdout.readline()
            if not line:
                await self._queue.put({"type": "error", "message": "core process exited"})
                return
            try:
                await self._queue.put(decode(line.decode("utf-8")))
            except Exception as exc:
                await self._queue.put({"type": "error", "message": f"invalid core event: {exc}"})
                return

    async def _read_stderr(self) -> None:
        assert self.process and self.process.stderr
        log_dir = self.config.data_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f"core-stderr-{self.session_id}.log"
        while True:
            line = await self.process.stderr.readline()
            if not line:
                return
            text = line.decode("utf-8", errors="replace")
            self._stderr_lines.append(text)
            self._stderr_lines = self._stderr_lines[-50:]
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(text)

    def stderr_tail(self) -> str:
        return "".join(self._stderr_lines)
