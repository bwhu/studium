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

    def distinct_problem_ids(self, conn: PooledConnection, course_id: str) -> set[str]:
        rows = conn.fetch_all(
            "SELECT DISTINCT `problem_id` FROM `attempts` WHERE `course_id` = %s",
            (course_id,),
        )
        return {str(row["problem_id"]) for row in rows}

    def list_by_problems(
        self, conn: PooledConnection, course_id: str, problem_ids: list[str], limit: int = 200
    ) -> list[AttemptEntity]:
        if not problem_ids:
            return []
        placeholders = ", ".join(["%s"] * len(problem_ids))
        rows = conn.fetch_all(
            "SELECT * FROM `attempts` WHERE `course_id` = %s AND `problem_id` IN ("
            f"{placeholders}) ORDER BY `id` DESC LIMIT {int(limit)}",
            [course_id, *problem_ids],
        )
        return [AttemptEntity.from_row(row) for row in rows]
