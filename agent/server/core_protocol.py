from __future__ import annotations

import json


def encode(event: dict) -> str:
    return json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"


def decode(line: bytes | str) -> dict:
    if isinstance(line, bytes):
        line = line.decode("utf-8")
    value = json.loads(line)
    if not isinstance(value, dict) or "type" not in value:
        raise ValueError("protocol event must be an object with type")
    return value
