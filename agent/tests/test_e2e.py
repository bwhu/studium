from __future__ import annotations

import json
import socket
import threading
import time
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import uvicorn

from server.config import load_config
from server.main import create_app


ROOT = Path(__file__).resolve().parent.parent


class FakeModelHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("content-length", "0"))
        payload = json.loads(self.rfile.read(length))
        has_tool = any(message.get("role") == "tool" for message in payload.get("messages", []))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        if not has_tool:
            delta = {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "concept_get",
                                        "arguments": json.dumps(
                                            {"course_id": "linalg", "concept_id": "elimination"}
                                        ),
                                    },
                                }
                            ]
                        },
                        "finish_reason": None,
                    }
                ]
            }
            self.wfile.write(f"data: {json.dumps(delta)}\n\n".encode())
            self.wfile.write(b'data: {"choices":[{"delta":{},"finish_reason":"tool_calls"}]}\n\n')
            self.wfile.write(
                b'data: {"choices":[],"usage":{"prompt_tokens":100,"completion_tokens":20}}\n\n'
            )
            self.wfile.write(b"data: [DONE]\n\n")
        else:
            delta = {"choices": [{"delta": {"content": "这是经过工具取回的消元讲解。"}, "finish_reason": None}]}
            self.wfile.write(f"data: {json.dumps(delta, ensure_ascii=False)}\n\n".encode())
            self.wfile.write(b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n')
            self.wfile.write(
                b'data: {"choices":[],"usage":{"prompt_tokens":180,"completion_tokens":30}}\n\n'
            )
            self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_port(port: int, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    raise TimeoutError(f"port {port} did not open")


def test_second_turn_rebuilds_core_with_history(tmp_path: Path, db_config) -> None:
    fake_port = free_port()
    fake = ThreadingHTTPServer(("127.0.0.1", fake_port), FakeModelHandler)
    fake_thread = threading.Thread(target=fake.serve_forever, daemon=True)
    fake_thread.start()

    app_port = free_port()
    config = replace(
        load_config(root=ROOT),
        database=db_config,
        data_dir=tmp_path,
        courses_dir=ROOT / "courses",
        proxy_host="127.0.0.1",
        proxy_port=app_port,
        llm=replace(load_config(root=ROOT).llm, base_url=f"http://127.0.0.1:{fake_port}", api_key="fake"),
    )
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=app_port, log_level="error"))
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()
    wait_port(app_port)
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{app_port}", timeout=60) as client:
            session = client.post("/api/sessions", json={"course_id": "linalg"}).json()
            for text in ("讲一下消元", "再讲一遍秩"):
                events = []
                with client.stream(
                    "POST",
                    "/api/chat/stream",
                    json={"session_id": session["id"], "text": text},
                ) as response:
                    assert response.status_code == 200, response.read().decode()
                    for line in response.iter_lines():
                        if line.startswith("data:"):
                            events.append(json.loads(line[5:].strip()))
                assert events[-1]["type"] == "done"
            stopped = client.post(f"/api/sessions/{session['id']}/stop").json()
            assert stopped["stopped"] is False
            messages = client.get(f"/api/sessions/{session['id']}/messages").json()["messages"]
            assert [item["role"] for item in messages] == ["user", "assistant", "user", "assistant"]
    finally:
        server.should_exit = True
        server_thread.join(timeout=10)
        fake.shutdown()
        fake.server_close()


def test_full_chat_stream(tmp_path: Path, db_config) -> None:
    fake_port = free_port()
    fake = ThreadingHTTPServer(("127.0.0.1", fake_port), FakeModelHandler)
    fake_thread = threading.Thread(target=fake.serve_forever, daemon=True)
    fake_thread.start()

    app_port = free_port()
    config = replace(
        load_config(root=ROOT),
        database=db_config,
        data_dir=tmp_path,
        courses_dir=ROOT / "courses",
        proxy_host="127.0.0.1",
        proxy_port=app_port,
        llm=replace(load_config(root=ROOT).llm, base_url=f"http://127.0.0.1:{fake_port}", api_key="fake"),
    )
    server = uvicorn.Server(uvicorn.Config(create_app(config), host="127.0.0.1", port=app_port, log_level="error"))
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()
    wait_port(app_port)
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{app_port}", timeout=60) as client:
            session = client.post("/api/sessions", json={"course_id": "linalg"}).json()
            events = []
            with client.stream(
                "POST",
                "/api/chat/stream",
                json={"session_id": session["id"], "text": "讲一下消元"},
            ) as response:
                assert response.status_code == 200, response.read().decode()
                for line in response.iter_lines():
                    if line.startswith("data:"):
                        events.append(json.loads(line[5:].strip()))
            types = [event["type"] for event in events]
            assert "tool_call" in types
            tool_events = [event for event in events if event["type"] == "tool_call"]
            assert [event["phase"] for event in tool_events] == ["start", "end"]
            assert tool_events[0]["name"] == "concept_get"
            assert tool_events[1]["is_error"] is False
            assert any(event.get("type") == "text_delta" and "消元" in event.get("content", "") for event in events)
            assert events[-1]["type"] == "done"
            assert events[-1]["reason"] == "stop"
            messages = client.get(f"/api/sessions/{session['id']}/messages").json()["messages"]
            assert [item["role"] for item in messages] == ["user", "assistant"]
            assistant = messages[1]
            assert [segment["type"] for segment in assistant["segments"]] == ["tool", "text"]
            assert assistant["segments"][0]["name"] == "concept_get"
            assert assistant["segments"][0]["status"] == "ok"
            assert "消元" in assistant["content"]
    finally:
        server.should_exit = True
        server_thread.join(timeout=10)
        fake.shutdown()
        fake.server_close()
