from __future__ import annotations

import sys
import traceback

from .loop import CoreLoop, ProtocolViolation
from .protocol import PROTOCOL_VERSION, decode, encode


def emit(event: dict) -> None:
    sys.stdout.write(encode(event))
    sys.stdout.flush()


def read_event() -> dict:
    line = sys.stdin.readline()
    if not line:
        raise ProtocolViolation("host closed stdin")
    return decode(line)


def main() -> int:
    try:
        start = read_event()
        if start["type"] != "start":
            raise ProtocolViolation("first event must be start")
        if start.get("protocol_version") != PROTOCOL_VERSION:
            raise ProtocolViolation(f"unsupported protocol_version: {start.get('protocol_version')}")
        CoreLoop(start, emit, read_event).run()
        return 0
    except Exception as exc:
        sys.stderr.write(f"{type(exc).__name__}: {exc}\n")
        sys.stderr.write(traceback.format_exc())
        sys.stderr.flush()
        emit({"type": "error", "message": str(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
