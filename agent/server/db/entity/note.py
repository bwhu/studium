from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar

from .base import Column, Entity, Index


@dataclass
class StudyNoteEntity(Entity):
    __table__: ClassVar[str] = "study_notes"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("id", "BIGINT", primary_key=True, auto_increment=True),
        Column("session_id", "VARCHAR(64)", nullable=True, references="sessions(id)", on_delete="SET NULL"),
        Column("course_id", "VARCHAR(64)"),
        Column("note", "TEXT"),
        Column("created_at", "DATETIME(6)"),
    )
    __indexes__: ClassVar[tuple[Index, ...]] = (
        Index("idx_notes_course", ("course_id", "id")),
    )

    id: int | None
    session_id: str | None
    course_id: str
    note: str
    created_at: datetime
