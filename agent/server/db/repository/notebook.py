from __future__ import annotations

from typing import Protocol

from ..clock import utc_now
from ..dao import NotebookDao
from ..entity import NotebookEntryEntity
from ..pool import ConnectionPool


class NotebookRepository(Protocol):
    def list(self, course_id: str, concept_id: str | None = None, limit: int = 50) -> list[NotebookEntryEntity]: ...

    def get(self, entry_id: int) -> NotebookEntryEntity | None: ...

    def create(
        self,
        course_id: str,
        concept_id: str | None,
        session_id: str | None,
        title: str,
        body: str,
    ) -> NotebookEntryEntity: ...

    def update(self, entry_id: int, title: str, body: str) -> NotebookEntryEntity | None: ...

    def delete(self, entry_id: int) -> bool: ...


class MySqlNotebookRepository:
    def __init__(self, pool: ConnectionPool, dao: NotebookDao | None = None):
        self.pool = pool
        self.dao = dao or NotebookDao()

    def list(self, course_id: str, concept_id: str | None = None, limit: int = 50) -> list[NotebookEntryEntity]:
        with self.pool.connection() as conn:
            entries = self.dao.list_recent(conn, course_id, concept_id, limit)
        return sorted(entries, key=lambda item: (item.updated_at, item.id or 0), reverse=True)

    def get(self, entry_id: int) -> NotebookEntryEntity | None:
        with self.pool.connection() as conn:
            return self.dao.find_one(conn, {"id": entry_id})

    def create(
        self,
        course_id: str,
        concept_id: str | None,
        session_id: str | None,
        title: str,
        body: str,
    ) -> NotebookEntryEntity:
        now = utc_now()
        with self.pool.connection() as conn:
            entry_id = self.dao.insert(
                conn,
                {
                    "course_id": course_id,
                    "concept_id": concept_id,
                    "session_id": session_id,
                    "title": title,
                    "body": body,
                    "created_at": now,
                    "updated_at": now,
                },
            )
            stored = self.dao.find_one(conn, {"id": entry_id})
        if stored is None:
            raise RuntimeError(f"notebook entry {entry_id} disappeared after insert")
        return stored

    def update(self, entry_id: int, title: str, body: str) -> NotebookEntryEntity | None:
        with self.pool.connection() as conn:
            changed = self.dao.update(
                conn,
                {"title": title, "body": body, "updated_at": utc_now()},
                {"id": entry_id},
            )
            if not changed:
                return None
            return self.dao.find_one(conn, {"id": entry_id})

    def delete(self, entry_id: int) -> bool:
        with self.pool.connection() as conn:
            removed = self.dao.delete(conn, {"id": entry_id})
        return removed > 0
