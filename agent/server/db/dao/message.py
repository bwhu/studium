from __future__ import annotations

from typing import Any

from ..entity import MessageEntity
from ..pool import PooledConnection
from .base import BaseDao


class MessageDao(BaseDao[MessageEntity]):
    entity = MessageEntity

    def count_by_session(self, conn: PooledConnection, session_ids: list[str] | None = None) -> dict[str, int]:
        sql = "SELECT `session_id`, COUNT(*) AS `total` FROM `messages` WHERE `role` IN ('user', 'assistant')"
        params: list[Any] = []
        if session_ids:
            placeholders = ", ".join(["%s"] * len(session_ids))
            sql += f" AND `session_id` IN ({placeholders})"
            params.extend(session_ids)
        sql += " GROUP BY `session_id`"
        return {str(row["session_id"]): int(row["total"]) for row in conn.fetch_all(sql, params)}

    def turn_counts(self, conn: PooledConnection, session_ids: list[str] | None = None) -> dict[str, int]:
        sql = "SELECT `session_id`, COUNT(*) AS `total` FROM `messages` WHERE `role` = 'user'"
        params: list[Any] = []
        if session_ids:
            placeholders = ", ".join(["%s"] * len(session_ids))
            sql += f" AND `session_id` IN ({placeholders})"
            params.extend(session_ids)
        sql += " GROUP BY `session_id`"
        return {str(row["session_id"]): int(row["total"]) for row in conn.fetch_all(sql, params)}

    def first_user_contents(self, conn: PooledConnection, session_ids: list[str] | None = None) -> dict[str, str]:
        sql = (
            "SELECT `m`.`session_id`, `m`.`content` FROM `messages` `m`"
            " JOIN (SELECT `session_id`, MIN(`id`) AS `first_id` FROM `messages`"
            " WHERE `role` = 'user' GROUP BY `session_id`) `f` ON `m`.`id` = `f`.`first_id`"
        )
        params: list[Any] = []
        if session_ids:
            placeholders = ", ".join(["%s"] * len(session_ids))
            sql += f" WHERE `m`.`session_id` IN ({placeholders})"
            params.extend(session_ids)
        return {str(row["session_id"]): str(row["content"] or "") for row in conn.fetch_all(sql, params)}

    def list_after(self, conn: PooledConnection, session_id: str, after_id: int = 0) -> list[MessageEntity]:
        rows = conn.fetch_all(
            "SELECT * FROM `messages` WHERE `session_id` = %s AND `id` > %s ORDER BY `id` ASC",
            (session_id, after_id),
        )
        return [MessageEntity.from_row(row) for row in rows]

    def mark_summary(self, conn: PooledConnection, message_id: int, session_id: str) -> int:
        return self.update(conn, {"role": "summary"}, {"id": message_id, "session_id": session_id})

    def update_content(self, conn: PooledConnection, message_id: int, content: str, payload: dict[str, Any]) -> int:
        return self.update(conn, {"content": content, "payload": payload}, {"id": message_id})
