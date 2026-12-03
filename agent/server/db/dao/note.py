from __future__ import annotations

from ..entity import StudyNoteEntity
from ..pool import PooledConnection
from .base import BaseDao


class NoteDao(BaseDao[StudyNoteEntity]):
    entity = StudyNoteEntity

    def list_recent(self, conn: PooledConnection, course_id: str, limit: int = 20) -> list[StudyNoteEntity]:
        return self.find_all(conn, {"course_id": course_id}, order_by=("id", "DESC"), limit=limit)
