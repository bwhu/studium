from __future__ import annotations

from typing import Any, Protocol

from ..clock import utc_now
from ..dao import MessageDao, SessionDao
from ..entity import MessageEntity
from ..pool import ConnectionPool


class TranscriptRepository(Protocol):
    def append(
        self,
        session_id: str,
        role: str,
        content: str,
        payload: dict[str, Any],
        tool_name: str | None = None,
        tool_args: dict[str, Any] | None = None,
        tool_call_id: str | None = None,
    ) -> int: ...

    def update(self, message_id: int, content: str, payload: dict[str, Any]) -> None: ...

    def history(self, session_id: str, after_id: int = 0) -> list[MessageEntity]: ...

    def counts(self, session_ids: list[str] | None = None) -> dict[str, int]: ...

    def turn_counts(self, session_ids: list[str] | None = None) -> dict[str, int]: ...

    def previews(self, session_ids: list[str] | None = None) -> dict[str, str]: ...

    def get(self, message_id: int) -> MessageEntity | None: ...

    def activate_summary(self, session_id: str, message_id: int) -> None: ...


class MySqlTranscriptRepository:
    def __init__(self, pool: ConnectionPool, messages: MessageDao | None = None, sessions: SessionDao | None = None):
        self.pool = pool
        self.messages = messages or MessageDao()
        self.sessions = sessions or SessionDao()

    def append(
        self,
        session_id: str,
        role: str,
        content: str,
        payload: dict[str, Any],
        tool_name: str | None = None,
        tool_args: dict[str, Any] | None = None,
        tool_call_id: str | None = None,
    ) -> int:
        entity = MessageEntity(
            id=None,
            session_id=session_id,
            role=role,
            content=content,
            tool_name=tool_name,
            tool_args=tool_args,
            tool_call_id=tool_call_id,
            payload=payload,
            created_at=utc_now(),
        )
        with self.pool.connection() as conn:
            return self.messages.insert(conn, entity.to_row())

    def update(self, message_id: int, content: str, payload: dict[str, Any]) -> None:
        with self.pool.connection() as conn:
            self.messages.update_content(conn, message_id, content, payload)

    def history(self, session_id: str, after_id: int = 0) -> list[MessageEntity]:
        with self.pool.connection() as conn:
            return self.messages.list_after(conn, session_id, after_id)

    def counts(self, session_ids: list[str] | None = None) -> dict[str, int]:
        with self.pool.connection() as conn:
            return self.messages.count_by_session(conn, session_ids)

    def turn_counts(self, session_ids: list[str] | None = None) -> dict[str, int]:
        with self.pool.connection() as conn:
            return self.messages.turn_counts(conn, session_ids)

    def previews(self, session_ids: list[str] | None = None) -> dict[str, str]:
        with self.pool.connection() as conn:
            return self.messages.first_user_contents(conn, session_ids)

    def get(self, message_id: int) -> MessageEntity | None:
        with self.pool.connection() as conn:
            return self.messages.find_one(conn, {"id": message_id})

    def activate_summary(self, session_id: str, message_id: int) -> None:
        with self.pool.connection() as conn:
            self.messages.mark_summary(conn, message_id, session_id)
            self.sessions.set_active_summary(conn, session_id, message_id)
