from __future__ import annotations

from datetime import datetime

from ..entity import SessionEntity
from ..pool import PooledConnection
from .base import BaseDao


class SessionDao(BaseDao[SessionEntity]):
    entity = SessionEntity

    def list_recent(self, conn: PooledConnection, course_id: str | None = None, limit: int = 100) -> list[SessionEntity]:
        conditions = {"course_id": course_id} if course_id else {}
        return self.find_all(conn, conditions, order_by=("started_at", "DESC"), limit=limit)

    def set_active_summary(self, conn: PooledConnection, session_id: str, message_id: int) -> int:
        return self.update(conn, {"active_summary_message_id": message_id}, {"id": session_id})

    def close_session(self, conn: PooledConnection, session_id: str, ended_at: datetime) -> int:
        return self.update(conn, {"ended_at": ended_at}, {"id": session_id})

    def rename(self, conn: PooledConnection, session_id: str, title: str) -> int:
        return self.update(conn, {"title": title}, {"id": session_id})
