from __future__ import annotations

from typing import Protocol

from ..clock import utc_now
from ..dao import SettingDao
from ..pool import ConnectionPool


class SettingsRepository(Protocol):
    def load(self, keys: list[str]) -> dict[str, str]: ...

    def all(self) -> dict[str, str]: ...

    def put(self, key: str, value: str) -> None: ...

    def remove(self, key: str) -> None: ...


class MySqlSettingsRepository:
    def __init__(self, pool: ConnectionPool, dao: SettingDao | None = None):
        self.pool = pool
        self.dao = dao or SettingDao()

    def load(self, keys: list[str]) -> dict[str, str]:
        with self.pool.connection() as conn:
            return self.dao.get_many(conn, keys)

    def all(self) -> dict[str, str]:
        with self.pool.connection() as conn:
            records = self.dao.list_all(conn)
        return {record.key: record.value for record in records}

    def put(self, key: str, value: str) -> None:
        with self.pool.connection() as conn:
            self.dao.upsert(conn, key, value, utc_now())

    def remove(self, key: str) -> None:
        with self.pool.connection() as conn:
            self.dao.remove(conn, key)
