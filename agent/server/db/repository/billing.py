from __future__ import annotations

from typing import Protocol

from ..clock import start_of_month, start_of_today, utc_now
from ..dao import LlmCallDao
from ..entity import LlmCallEntity
from ..pool import ConnectionPool


class BillingRepository(Protocol):
    def record_call(
        self,
        session_id: str | None,
        request_id: str | None,
        purpose: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cached_tokens: int,
        unit_in: float,
        unit_out: float,
        estimated: bool,
        latency_ms: int,
    ) -> None: ...

    def summary(self) -> dict: ...

    def session_calls(self, session_id: str, limit: int = 100) -> list[LlmCallEntity]: ...


class MySqlBillingRepository:
    def __init__(self, pool: ConnectionPool, dao: LlmCallDao | None = None):
        self.pool = pool
        self.dao = dao or LlmCallDao()

    def record_call(
        self,
        session_id: str | None,
        request_id: str | None,
        purpose: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cached_tokens: int,
        unit_in: float,
        unit_out: float,
        estimated: bool,
        latency_ms: int,
    ) -> None:
        cost = (prompt_tokens * unit_in + completion_tokens * unit_out) / 1_000_000
        entity = LlmCallEntity(
            id=None,
            session_id=session_id,
            request_id=request_id,
            purpose=purpose,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cached_tokens=cached_tokens,
            unit_in=unit_in,
            unit_out=unit_out,
            cost=cost,
            estimated=estimated,
            latency_ms=latency_ms,
            created_at=utc_now(),
        )
        with self.pool.connection() as conn:
            self.dao.insert(conn, entity.to_row())

    def summary(self) -> dict:
        with self.pool.connection() as conn:
            return self.dao.summary(conn, start_of_today(), start_of_month())

    def session_calls(self, session_id: str, limit: int = 100) -> list[LlmCallEntity]:
        with self.pool.connection() as conn:
            return self.dao.list_by_session(conn, session_id, limit)
