from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class DbConfig:
    host: str = "127.0.0.1"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "learning_agent"
    charset: str = "utf8mb4"
    pool_size: int = 5
    pool_timeout: float = 5.0
    connect_timeout: int = 5
    read_timeout: int = 30
    write_timeout: int = 30

    @property
    def endpoint(self) -> str:
        return f"{self.host}:{self.port}/{self.database}"

    def connect_kwargs(self, database: str | None = None) -> dict[str, Any]:
        return {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": database if database is not None else self.database,
            "charset": self.charset,
            "connect_timeout": self.connect_timeout,
            "read_timeout": self.read_timeout,
            "write_timeout": self.write_timeout,
            "autocommit": False,
            "init_command": "SET sql_mode='STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION', time_zone='+00:00'",
        }

    def with_database(self, database: str) -> "DbConfig":
        return DbConfig(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=database,
            charset=self.charset,
            pool_size=self.pool_size,
            pool_timeout=self.pool_timeout,
            connect_timeout=self.connect_timeout,
            read_timeout=self.read_timeout,
            write_timeout=self.write_timeout,
        )


ENV_KEYS = {
    "host": "MYSQL_HOST",
    "port": "MYSQL_PORT",
    "user": "MYSQL_USER",
    "password": "MYSQL_PASSWORD",
    "database": "MYSQL_DATABASE",
    "pool_size": "MYSQL_POOL_SIZE",
    "pool_timeout": "MYSQL_POOL_TIMEOUT",
}


def from_mapping(raw: Mapping[str, Any] | None) -> DbConfig:
    data = dict(raw or {})
    base = DbConfig(
        host=str(data.get("host", "127.0.0.1")),
        port=int(data.get("port", 3306)),
        user=str(data.get("user", "root")),
        password=str(data.get("password", "")),
        database=str(data.get("database", "learning_agent")),
        charset=str(data.get("charset", "utf8mb4")),
        pool_size=int(data.get("pool_size", 5)),
        pool_timeout=float(data.get("pool_timeout", 5.0)),
        connect_timeout=int(data.get("connect_timeout", 5)),
        read_timeout=int(data.get("read_timeout", 30)),
        write_timeout=int(data.get("write_timeout", 30)),
    )
    overrides: dict[str, Any] = {}
    for field, env in ENV_KEYS.items():
        value = os.environ.get(env)
        if value:
            overrides[field] = value
    if not overrides:
        return base
    merged = base.__dict__ | overrides
    return DbConfig(
        host=str(merged["host"]),
        port=int(merged["port"]),
        user=str(merged["user"]),
        password=str(merged["password"]),
        database=str(merged["database"]),
        charset=str(merged["charset"]),
        pool_size=int(merged["pool_size"]),
        pool_timeout=float(merged["pool_timeout"]),
        connect_timeout=int(merged["connect_timeout"]),
        read_timeout=int(merged["read_timeout"]),
        write_timeout=int(merged["write_timeout"]),
    )
