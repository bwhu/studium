from __future__ import annotations

from typing import Any

from ..entity import MasteryEntity
from ..pool import PooledConnection
from .base import BaseDao


class MasteryDao(BaseDao[MasteryEntity]):
    entity = MasteryEntity

    def list_by_course(self, conn: PooledConnection, course_id: str) -> list[MasteryEntity]:
        return self.find_all(conn, {"course_id": course_id}, order_by=("concept_id", "ASC"))

    def upsert(self, conn: PooledConnection, row: dict[str, Any]) -> None:
        columns = self.entity.__columns__
        names = ", ".join(column.quoted for column in columns)
        placeholders = ", ".join(["%s"] * len(columns))
        updates = ", ".join(
            f"{column.quoted} = VALUES({column.quoted})" for column in columns if not column.primary_key
        )
        params = [self._serialize(column.name, row[column.name]) for column in columns]
        conn.execute(
            f"INSERT INTO `{self.table}` ({names}) VALUES ({placeholders}) ON DUPLICATE KEY UPDATE {updates}",
            params,
        )
