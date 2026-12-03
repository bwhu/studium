from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, ClassVar

from .base import Column, Entity


@dataclass
class MasteryEntity(Entity):
    __table__: ClassVar[str] = "mastery"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("course_id", "VARCHAR(64)", primary_key=True),
        Column("concept_id", "VARCHAR(128)", primary_key=True),
        Column("state", "VARCHAR(16)"),
        Column("evidence", "JSON", nullable=True, json_column=True),
        Column("updated_at", "DATETIME(6)"),
    )

    course_id: str
    concept_id: str
    state: str
    evidence: dict[str, Any] | None
    updated_at: datetime
