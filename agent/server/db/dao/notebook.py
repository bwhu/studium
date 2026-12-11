from __future__ import annotations

from ..entity import NotebookEntryEntity
from ..pool import PooledConnection
from .base import BaseDao


class NotebookDao(BaseDao[NotebookEntryEntity]):
    entity = NotebookEntryEntity

    def list_recent(
        self,
        conn: PooledConnection,
        course_id: str,
        concept_id: str | None = None,
        limit: int = 50,
    ) -> list[NotebookEntryEntity]:
        conditions: dict[str, object] = {"course_id": course_id}
        if concept_id is not None:
            conditions["concept_id"] = concept_id
        return self.find_all(conn, conditions, order_by=("updated_at", "DESC"), limit=limit)
