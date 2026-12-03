from __future__ import annotations

from datetime import datetime

from ..entity import SettingEntity
from ..pool import PooledConnection
from .base import BaseDao, build_where


class SettingDao(BaseDao[SettingEntity]):
    entity = SettingEntity

    def get_many(self, conn: PooledConnection, keys: list[str]) -> dict[str, str]:
        if not keys:
            return {}
        where_sql, params = build_where(self.columns, {"key": keys})
        rows = conn.fetch_all(f"SELECT `key`, `value` FROM `settings` WHERE {where_sql}", params)
        return {str(row["key"]): str(row["value"]) for row in rows}

    def list_all(self, conn: PooledConnection) -> list[SettingEntity]:
        return self.find_all(conn, order_by=("key", "ASC"))

    def upsert(self, conn: PooledConnection, key: str, value: str, updated_at: datetime) -> None:
        conn.execute(
            """INSERT INTO `settings` (`key`, `value`, `updated_at`) VALUES (%s, %s, %s)
               ON DUPLICATE KEY UPDATE `value` = VALUES(`value`), `updated_at` = VALUES(`updated_at`)""",
            (key, value, updated_at),
        )

    def remove(self, conn: PooledConnection, key: str) -> int:
        return self.delete(conn, {"key": key})
