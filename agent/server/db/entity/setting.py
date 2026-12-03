from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar

from .base import Column, Entity


@dataclass
class SettingEntity(Entity):
    __table__: ClassVar[str] = "settings"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("key", "VARCHAR(64)", primary_key=True),
        Column("value", "TEXT"),
        Column("updated_at", "DATETIME(6)"),
    )

    key: str
    value: str
    updated_at: datetime
