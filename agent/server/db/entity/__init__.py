from __future__ import annotations

from .attempt import AttemptEntity
from .base import Column, Entity, Index
from .llm_call import LlmCallEntity
from .mastery import MasteryEntity
from .message import MessageEntity
from .note import StudyNoteEntity
from .notebook import NotebookEntryEntity
from .session import SessionEntity
from .setting import SettingEntity

ENTITIES: tuple[type[Entity], ...] = (
    SessionEntity,
    MessageEntity,
    MasteryEntity,
    AttemptEntity,
    StudyNoteEntity,
    NotebookEntryEntity,
    LlmCallEntity,
    SettingEntity,
)

__all__ = [
    "ENTITIES",
    "AttemptEntity",
    "Column",
    "Entity",
    "Index",
    "LlmCallEntity",
    "MasteryEntity",
    "MessageEntity",
    "NotebookEntryEntity",
    "SessionEntity",
    "SettingEntity",
    "StudyNoteEntity",
]
