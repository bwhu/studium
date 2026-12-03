from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar

from .base import Column, Entity, Index


@dataclass
class SessionEntity(Entity):
    __table__: ClassVar[str] = "sessions"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("id", "VARCHAR(64)", primary_key=True),
        Column("course_id", "VARCHAR(64)"),
        Column("title", "VARCHAR(255)", nullable=True),
        Column("active_summary_message_id", "BIGINT", nullable=True),
        Column("started_at", "DATETIME(6)"),
        Column("ended_at", "DATETIME(6)", nullable=True),
    )
    __indexes__: ClassVar[tuple[Index, ...]] = (
        Index("idx_sessions_course", ("course_id", "started_at")),
    )

    id: str
    course_id: str
    title: str | None
    active_summary_message_id: int | None
    started_at: datetime
    ended_at: datetime | None
