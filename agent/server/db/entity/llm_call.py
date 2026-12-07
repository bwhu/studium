from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar

from .base import Column, Entity, Index


@dataclass
class LlmCallEntity(Entity):
    __table__: ClassVar[str] = "llm_calls"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("id", "BIGINT", primary_key=True, auto_increment=True),
        Column("session_id", "VARCHAR(64)", nullable=True, references="sessions(id)", on_delete="SET NULL"),
        Column("request_id", "VARCHAR(64)", nullable=True),
        Column("purpose", "VARCHAR(16)"),
        Column("model", "VARCHAR(64)"),
        Column("prompt_tokens", "INT"),
        Column("completion_tokens", "INT"),
        Column("cached_tokens", "INT", default="0"),
        Column("unit_in", "DOUBLE"),
        Column("unit_out", "DOUBLE"),
        Column("cost", "DOUBLE"),
        Column("estimated", "TINYINT(1)", default="0"),
        Column("latency_ms", "INT", nullable=True),
        Column("created_at", "DATETIME(6)"),
    )
    __indexes__: ClassVar[tuple[Index, ...]] = (
        Index("idx_calls_time", ("created_at",)),
        Index("idx_calls_session", ("session_id", "id")),
    )

    id: int | None
    session_id: str | None
    request_id: str | None
    purpose: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    cached_tokens: int
    unit_in: float
    unit_out: float
    cost: float
    estimated: bool
    latency_ms: int | None
    created_at: datetime
