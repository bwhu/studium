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
                 COUNT(*) AS calls,
                 COALESCE(SUM(`prompt_tokens`), 0) AS tokens_in,
                 COALESCE(SUM(`completion_tokens`), 0) AS tokens_out,
                 COALESCE(SUM(CASE WHEN `estimated` = 1 THEN 1 ELSE 0 END), 0) AS estimated_calls
               FROM `llm_calls`""",
            (since_today, since_month),
        )
        if not row:
            return {
                "today": 0.0,
                "month": 0.0,
                "total": 0.0,
                "calls": 0,
                "tokens_in": 0,
                "tokens_out": 0,
                "estimated_calls": 0,
            }
        return dict(row)

    def list_by_session(self, conn: PooledConnection, session_id: str, limit: int = 100) -> list[LlmCallEntity]:
        return self.find_all(conn, {"session_id": session_id}, order_by=("id", "DESC"), limit=limit)
