from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar

from .base import Column, Entity, Index


@dataclass
class NotebookEntryEntity(Entity):
    __table__: ClassVar[str] = "notebook_entries"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("id", "BIGINT", primary_key=True, auto_increment=True),
        Column("course_id", "VARCHAR(64)"),
        Column("concept_id", "VARCHAR(64)", nullable=True),
        Column("session_id", "VARCHAR(64)", nullable=True, references="sessions(id)", on_delete="SET NULL"),
        Column("title", "VARCHAR(160)", default="''"),
        Column("body", "MEDIUMTEXT"),
        Column("created_at", "DATETIME(6)"),
        Column("updated_at", "DATETIME(6)"),
    )
    __indexes__: ClassVar[tuple[Index, ...]] = (
        Index("idx_notebook_concept", ("course_id", "concept_id", "updated_at")),
    )

    id: int | None
    course_id: str
    concept_id: str | None
    session_id: str | None
    title: str
    body: str
    created_at: datetime
    updated_at: datetime
