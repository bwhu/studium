from __future__ import annotations

import os
import uuid
from pathlib import Path

import pymysql
import pytest

from server.db import Database, DbConfig
from server.db.entity import ENTITIES

ROOT = Path(__file__).resolve().parent.parent


def admin_config(database: str = "mysql") -> DbConfig:
    return DbConfig(
        host=os.environ.get("TEST_MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("TEST_MYSQL_PORT", "3306")),
        user=os.environ.get("TEST_MYSQL_USER", "root"),
        password=os.environ.get("TEST_MYSQL_PASSWORD", ""),
        database=database,
        pool_size=2,
    )


@pytest.fixture(scope="session")
def test_database_name() -> str:
    name = f"studium_test_{uuid.uuid4().hex[:8]}"
    conn = pymysql.connect(**admin_config().connect_kwargs())
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE `{name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()
    yield name
    conn = pymysql.connect(**admin_config().connect_kwargs())
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{name}`")
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def db_config(test_database_name: str) -> DbConfig:
    return admin_config(test_database_name)


@pytest.fixture
def db(db_config: DbConfig) -> Database:
    database = Database(db_config)
    database.migrate()
    with database.pool.connection() as conn:
        conn.execute("SET FOREIGN_KEY_CHECKS = 0")
        for entity in ENTITIES:
            conn.execute(f"TRUNCATE TABLE `{entity.__table__}`")
        conn.execute("SET FOREIGN_KEY_CHECKS = 1")
    yield database
    database.close()
