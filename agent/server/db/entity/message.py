from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, ClassVar

from .base import Column, Entity, Index


@dataclass
class MessageEntity(Entity):
    __table__: ClassVar[str] = "messages"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("id", "BIGINT", primary_key=True, auto_increment=True),
        Column("session_id", "VARCHAR(64)", references="sessions(id)", on_delete="CASCADE"),
        Column("role", "VARCHAR(16)"),
        Column("content", "MEDIUMTEXT"),
        Column("tool_name", "VARCHAR(64)", nullable=True),
        Column("tool_args", "JSON", nullable=True, json_column=True),
        Column("tool_call_id", "VARCHAR(64)", nullable=True),
        Column("payload", "JSON", json_column=True),
        Column("created_at", "DATETIME(6)"),
    )
    __indexes__: ClassVar[tuple[Index, ...]] = (
        Index("idx_messages_session", ("session_id", "id")),
    )

    id: int | None
    session_id: str
    role: str
    content: str
    tool_name: str | None
    tool_args: dict[str, Any] | None
    tool_call_id: str | None
    payload: dict[str, Any]
    created_at: datetime
