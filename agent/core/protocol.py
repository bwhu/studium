from __future__ import annotations

import json


PROTOCOL_VERSION = 1


def encode(event: dict) -> str:
    return json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"


def decode(line: str) -> dict:
    value = json.loads(line)
    if not isinstance(value, dict) or "type" not in value:
        raise ValueError("protocol event must be an object with type")
    return value
