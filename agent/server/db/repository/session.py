from __future__ import annotations

from datetime import datetime
from typing import Protocol

from ..clock import utc_now
from ..dao import SessionDao
from ..entity import SessionEntity
from ..pool import ConnectionPool


class SessionRepository(Protocol):
    def create(self, session_id: str, course_id: str, title: str | None = None) -> SessionEntity: ...

    def get(self, session_id: str) -> SessionEntity | None: ...

    def find_all(self, course_id: str | None = None, limit: int = 100) -> list[SessionEntity]: ...

    def rename(self, session_id: str, title: str) -> None: ...

    def close(self, session_id: str, ended_at: datetime | None = None) -> None: ...


class MySqlSessionRepository:
    def __init__(self, pool: ConnectionPool, dao: SessionDao | None = None):
        self.pool = pool
        self.dao = dao or SessionDao()

    def create(self, session_id: str, course_id: str, title: str | None = None) -> SessionEntity:
        entity = SessionEntity(
            id=session_id,
            course_id=course_id,
            title=title,
            active_summary_message_id=None,
            started_at=utc_now(),
            ended_at=None,
        )
        with self.pool.connection() as conn:
            self.dao.insert(conn, entity.to_row())
        return entity

    def get(self, session_id: str) -> SessionEntity | None:
        with self.pool.connection() as conn:
            return self.dao.find_one(conn, {"id": session_id})

    def find_all(self, course_id: str | None = None, limit: int = 100) -> list[SessionEntity]:
        with self.pool.connection() as conn:
            return self.dao.list_recent(conn, course_id, limit)

    def close(self, session_id: str, ended_at: datetime | None = None) -> None:
        with self.pool.connection() as conn:
            self.dao.close_session(conn, session_id, ended_at or utc_now())

    def rename(self, session_id: str, title: str) -> None:
        with self.pool.connection() as conn:
            self.dao.rename(conn, session_id, title)
