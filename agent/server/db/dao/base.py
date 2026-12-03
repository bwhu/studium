from __future__ import annotations

import json
from typing import Any, Generic, Iterable, Sequence, TypeVar

from ..entity import Column, Entity
from ..pool import PooledConnection

T = TypeVar("T", bound=Entity)


def build_where(columns: dict[str, Column], conditions: dict[str, Any]) -> tuple[str, list[Any]]:
    parts: list[str] = []
    params: list[Any] = []
    for name, value in conditions.items():
        if name not in columns:
            raise KeyError(f"unknown column: {name}")
        column = columns[name]
        if value is None:
            parts.append(f"{column.quoted} IS NULL")
        elif isinstance(value, (list, tuple, set)):
            values = list(value)
            if not values:
                parts.append("1 = 0")
                continue
            placeholders = ", ".join(["%s"] * len(values))
            parts.append(f"{column.quoted} IN ({placeholders})")
            params.extend(values)
        else:
            parts.append(f"{column.quoted} = %s")
            params.append(value)
    if not parts:
        return "1 = 1", []
    return " AND ".join(parts), params


class BaseDao(Generic[T]):
    """单表 CRUD 基类：SQL 由实体元数据派生，列名全部经过白名单校验。"""

    entity: type[T]

    @property
    def table(self) -> str:
        return self.entity.__table__

    @property
    def columns(self) -> dict[str, Column]:
        return self.entity.column_map()

    def _serialize(self, name: str, value: Any) -> Any:
        column = self.columns[name]
        if column.json_column and value is not None and not isinstance(value, (str, bytes)):
            return json.dumps(value, ensure_ascii=False)
        return value

    def insert(self, conn: PooledConnection, row: dict[str, Any]) -> int:
        columns = [column for column in self.entity.__columns__ if not self._skip_on_insert(column, row)]
        names = ", ".join(column.quoted for column in columns)
        placeholders = ", ".join(["%s"] * len(columns))
        params = [self._serialize(column.name, row[column.name]) for column in columns]
        conn.execute(f"INSERT INTO `{self.table}` ({names}) VALUES ({placeholders})", params)
        return conn.last_row_id

    def _skip_on_insert(self, column: Column, row: dict[str, Any]) -> bool:
        return column.auto_increment and row.get(column.name) is None

    def update(self, conn: PooledConnection, values: dict[str, Any], conditions: dict[str, Any]) -> int:
        assignments: list[str] = []
        params: list[Any] = []
        for name, value in values.items():
            if name not in self.columns:
                raise KeyError(f"unknown column: {name}")
            assignments.append(f"{self.columns[name].quoted} = %s")
            params.append(self._serialize(name, value))
        if not assignments:
            return 0
        where_sql, where_params = build_where(self.columns, conditions)
        params.extend(where_params)
        return conn.execute(f"UPDATE `{self.table}` SET {', '.join(assignments)} WHERE {where_sql}", params)

    def delete(self, conn: PooledConnection, conditions: dict[str, Any]) -> int:
        where_sql, params = build_where(self.columns, conditions)
        return conn.execute(f"DELETE FROM `{self.table}` WHERE {where_sql}", params)

    def find_one(self, conn: PooledConnection, conditions: dict[str, Any]) -> T | None:
        where_sql, params = build_where(self.columns, conditions)
        row = conn.fetch_one(f"SELECT * FROM `{self.table}` WHERE {where_sql} LIMIT 1", params)
        return self.entity.from_row(row) if row else None

    def find_all(
        self,
        conn: PooledConnection,
        conditions: dict[str, Any] | None = None,
        order_by: tuple[str, str] | None = None,
        limit: int | None = None,
    ) -> list[T]:
        where_sql, params = build_where(self.columns, conditions or {})
        sql = f"SELECT * FROM `{self.table}` WHERE {where_sql}"
        if order_by:
            name, direction = order_by
            if name not in self.columns:
                raise KeyError(f"unknown column: {name}")
            if direction.upper() not in ("ASC", "DESC"):
                raise ValueError(f"invalid order direction: {direction}")
            sql += f" ORDER BY {self.columns[name].quoted} {direction.upper()}"
        if limit is not None:
            sql += f" LIMIT {int(limit)}"
        return [self.entity.from_row(row) for row in conn.fetch_all(sql, params)]

    def count(self, conn: PooledConnection, conditions: dict[str, Any] | None = None) -> int:
        where_sql, params = build_where(self.columns, conditions or {})
        value = conn.fetch_value(f"SELECT COUNT(*) FROM `{self.table}` WHERE {where_sql}", params)
        return int(value or 0)

    def exists(self, conn: PooledConnection, conditions: dict[str, Any]) -> bool:
        return self.count(conn, conditions) > 0

    def insert_many(self, conn: PooledConnection, rows: Iterable[dict[str, Any]]) -> int:
        total = 0
        for row in rows:
            self.insert(conn, row)
            total += 1
        return total

    @staticmethod
    def as_params(values: Sequence[Any]) -> tuple[Any, ...]:
        return tuple(values)
