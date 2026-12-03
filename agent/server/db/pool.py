from __future__ import annotations

import queue
import threading
from typing import Any, Iterable, Sequence

import pymysql
from pymysql.cursors import DictCursor

from .config import DbConfig


class DbError(RuntimeError):
    pass


class PooledConnection:
    """借出连接的包装：负责事务边界与归还，不暴露物理连接的关闭权。"""

    def __init__(self, pool: "ConnectionPool", raw: pymysql.connections.Connection):
        self._pool = pool
        self._raw = raw
        self._released = False

    def execute(self, sql: str, params: Sequence[Any] | None = None) -> int:
        with self._raw.cursor() as cursor:
            return cursor.execute(sql, params)

    def executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> int:
        with self._raw.cursor() as cursor:
            return cursor.executemany(sql, list(rows))

    def fetch_all(self, sql: str, params: Sequence[Any] | None = None) -> list[dict]:
        with self._raw.cursor(DictCursor) as cursor:
            cursor.execute(sql, params)
            return list(cursor.fetchall())

    def fetch_one(self, sql: str, params: Sequence[Any] | None = None) -> dict | None:
        with self._raw.cursor(DictCursor) as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()

    def fetch_value(self, sql: str, params: Sequence[Any] | None = None) -> Any:
        with self._raw.cursor() as cursor:
            cursor.execute(sql, params)
            row = cursor.fetchone()
            return row[0] if row else None

    @property
    def last_row_id(self) -> int:
        return int(self._raw.insert_id())

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        self._pool.release(self._raw)

    def __enter__(self) -> "PooledConnection":
        return self

    def __exit__(self, exc_type, exc, exc_tb) -> None:
        if exc_type is None:
            try:
                self._raw.commit()
            except Exception:
                self._raw.rollback()
                raise
            finally:
                self.release()
            return
        try:
            self._raw.rollback()
        finally:
            self.release()


class ConnectionPool:
    def __init__(self, config: DbConfig):
        self._config = config
        self._idle: queue.LifoQueue = queue.LifoQueue(maxsize=config.pool_size)
        self._lock = threading.Lock()
        self._size = 0
        self._closed = False

    @property
    def config(self) -> DbConfig:
        return self._config

    def _open(self) -> pymysql.connections.Connection:
        return pymysql.connect(**self._config.connect_kwargs())

    def _discard(self, raw: pymysql.connections.Connection) -> None:
        try:
            raw.close()
        except Exception:
            pass
        with self._lock:
            self._size = max(0, self._size - 1)

    def _alive(self, raw: pymysql.connections.Connection) -> bool:
        try:
            raw.ping(reconnect=False)
            return True
        except Exception:
            return False

    def acquire(self) -> PooledConnection:
        with self._lock:
            if self._closed:
                raise DbError("connection pool is closed")
        while True:
            try:
                raw = self._idle.get_nowait()
            except queue.Empty:
                break
            if self._alive(raw):
                return PooledConnection(self, raw)
            self._discard(raw)
        with self._lock:
            if self._size < self._config.pool_size:
                self._size += 1
                try:
                    raw = self._open()
                except pymysql.MySQLError as exc:
                    self._size -= 1
                    raise DbError(f"cannot connect to {self._config.endpoint}: {exc}") from exc
                return PooledConnection(self, raw)
        try:
            raw = self._idle.get(timeout=self._config.pool_timeout)
        except queue.Empty as exc:
            raise DbError("connection pool exhausted") from exc
        if self._alive(raw):
            return PooledConnection(self, raw)
        self._discard(raw)
        return self.acquire()

    def release(self, raw: pymysql.connections.Connection) -> None:
        with self._lock:
            closed = self._closed
        if closed:
            self._discard(raw)
            return
        try:
            self._idle.put_nowait(raw)
        except queue.Full:
            self._discard(raw)

    def connection(self) -> PooledConnection:
        return self.acquire()

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
        while True:
            try:
                raw = self._idle.get_nowait()
            except queue.Empty:
                break
            self._discard(raw)
