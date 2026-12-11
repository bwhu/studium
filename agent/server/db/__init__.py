from __future__ import annotations

from .config import DbConfig, from_mapping
from .pool import ConnectionPool, DbError
from .repository import (
    BillingRepository,
    MySqlBillingRepository,
    MySqlNotebookRepository,
    MySqlProgressRepository,
    MySqlSessionRepository,
    MySqlSettingsRepository,
    MySqlTranscriptRepository,
    NotebookRepository,
    ProgressRepository,
    SessionRepository,
    SettingsRepository,
    TranscriptRepository,
)
from .schema import SchemaError, SchemaManager, SchemaReport


class Database:
    """数据层门面：组合连接池、Schema 生命周期与各领域 Repository。"""

    def __init__(self, config: DbConfig):
        self.config = config
        self.pool = ConnectionPool(config)
        self.schema = SchemaManager(self.pool)
        self.sessions: SessionRepository = MySqlSessionRepository(self.pool)
        self.transcript: TranscriptRepository = MySqlTranscriptRepository(self.pool)
        self.progress: ProgressRepository = MySqlProgressRepository(self.pool)
        self.billing: BillingRepository = MySqlBillingRepository(self.pool)
        self.notebook: NotebookRepository = MySqlNotebookRepository(self.pool)
        self.settings: SettingsRepository = MySqlSettingsRepository(self.pool)

    def migrate(self) -> SchemaReport:
        return self.schema.sync()

    def health(self) -> dict:
        with self.pool.connection() as conn:
            row = conn.fetch_one("SELECT VERSION() AS version, DATABASE() AS db")
        return {
            "ok": True,
            "server_version": str(row["version"]) if row else "unknown",
            "database": str(row["db"]) if row else self.config.database,
            "pool_size": self.config.pool_size,
        }

    def close(self) -> None:
        self.pool.close()


__all__ = [
    "BillingRepository",
    "DbConfig",
    "DbError",
    "Database",
    "NotebookRepository",
    "ProgressRepository",
    "SchemaError",
    "SchemaReport",
    "SessionRepository",
    "SettingsRepository",
    "TranscriptRepository",
    "from_mapping",
]
