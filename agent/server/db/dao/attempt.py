from __future__ import annotations

from ..entity import AttemptEntity
from ..pool import PooledConnection
from .base import BaseDao


class AttemptDao(BaseDao[AttemptEntity]):
    entity = AttemptEntity

    def list_recent(self, conn: PooledConnection, course_id: str, limit: int = 50) -> list[AttemptEntity]:
        return self.find_all(conn, {"course_id": course_id}, order_by=("id", "DESC"), limit=limit)

    def list_by_session(self, conn: PooledConnection, session_id: str, course_id: str) -> list[AttemptEntity]:
        return self.find_all(
            conn,
            {"session_id": session_id, "course_id": course_id},
            order_by=("id", "DESC"),
        )

    def list_by_problem(
        self, conn: PooledConnection, course_id: str, problem_id: str, limit: int = 20
    ) -> list[AttemptEntity]:
        return self.find_all(
            conn,
            {"course_id": course_id, "problem_id": problem_id},
            order_by=("id", "DESC"),
            limit=limit,
        )

    def distinct_problem_ids(self, conn: PooledConnection, session_id: str, course_id: str) -> set[str]:
        rows = conn.fetch_all(
            "SELECT DISTINCT `problem_id` FROM `attempts` WHERE `session_id` = %s AND `course_id` = %s",
            (session_id, course_id),
        )
        return {str(row["problem_id"]) for row in rows}
