from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, ClassVar

from .base import Column, Entity, Index


@dataclass
class AttemptEntity(Entity):
    __table__: ClassVar[str] = "attempts"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("id", "BIGINT", primary_key=True, auto_increment=True),
        Column("session_id", "VARCHAR(64)", nullable=True, references="sessions(id)", on_delete="SET NULL"),
        Column("course_id", "VARCHAR(64)"),
        Column("problem_id", "VARCHAR(128)"),
        Column("submission", "JSON", json_column=True),
        Column("correct", "TINYINT(1)", nullable=True),
        Column("passed", "JSON", nullable=True, json_column=True),
        Column("failed", "JSON", nullable=True, json_column=True),
        Column("created_at", "DATETIME(6)"),
    )
    __indexes__: ClassVar[tuple[Index, ...]] = (
        Index("idx_attempts_problem", ("course_id", "problem_id", "id")),
        Index("idx_attempts_session", ("session_id", "course_id", "id")),
    )

    id: int | None
    session_id: str | None
    course_id: str
    problem_id: str
    submission: dict[str, Any]
    correct: bool | None
    passed: list[str] | None
    failed: list[str] | None
    created_at: datetime
