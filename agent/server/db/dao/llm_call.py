from __future__ import annotations

from datetime import datetime

from ..entity import LlmCallEntity
from ..pool import PooledConnection
from .base import BaseDao


class LlmCallDao(BaseDao[LlmCallEntity]):
    entity = LlmCallEntity

    def summary(self, conn: PooledConnection, since_today: datetime, since_month: datetime) -> dict:
        row = conn.fetch_one(
            """SELECT
                 COALESCE(SUM(CASE WHEN `created_at` >= %s THEN `cost` END), 0) AS today,
                 COALESCE(SUM(CASE WHEN `created_at` >= %s THEN `cost` END), 0) AS month,
                 COALESCE(SUM(`cost`), 0) AS total,
                 COUNT(*) AS calls
               FROM `llm_calls`""",
            (since_today, since_month),
        )
        return dict(row) if row else {"today": 0.0, "month": 0.0, "total": 0.0, "calls": 0}

    def list_by_session(self, conn: PooledConnection, session_id: str, limit: int = 100) -> list[LlmCallEntity]:
        return self.find_all(conn, {"session_id": session_id}, order_by=("id", "DESC"), limit=limit)
