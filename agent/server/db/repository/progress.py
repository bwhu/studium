from __future__ import annotations

from dataclasses import replace
from typing import Any, Protocol

from ..clock import utc_now
from ..dao import AttemptDao, MasteryDao, NoteDao
from ..entity import AttemptEntity, MasteryEntity, StudyNoteEntity
from ..pool import ConnectionPool


class ProgressRepository(Protocol):
    def mastery_map(self, course_id: str) -> dict[str, MasteryEntity]: ...

    def mastery_state(self, course_id: str, concept_id: str) -> str: ...

    def set_mastery(
        self, course_id: str, concept_id: str, state: str, evidence: dict[str, Any] | None = None
    ) -> MasteryEntity: ...

    def record_attempt(
        self,
        session_id: str | None,
        course_id: str,
        problem_id: str,
        submission: dict[str, Any],
        correct: bool | None,
        passed: list[str] | None = None,
        failed: list[str] | None = None,
    ) -> AttemptEntity: ...

    def recent_attempts(self, course_id: str, limit: int = 50) -> list[AttemptEntity]: ...

    def attempts_for_problems(
        self, course_id: str, problem_ids: list[str], limit: int = 200
    ) -> list[AttemptEntity]: ...

    def session_attempts(self, session_id: str, course_id: str) -> list[AttemptEntity]: ...

    def problem_attempts(self, course_id: str, problem_id: str, limit: int = 20) -> list[AttemptEntity]: ...

    def seen_problems(self, course_id: str) -> set[str]: ...

    def add_note(self, session_id: str | None, course_id: str, note: str) -> StudyNoteEntity: ...

    def recent_notes(self, course_id: str, limit: int = 20) -> list[StudyNoteEntity]: ...


class MySqlProgressRepository:
    def __init__(
        self,
        pool: ConnectionPool,
        mastery: MasteryDao | None = None,
        attempts: AttemptDao | None = None,
        notes: NoteDao | None = None,
    ):
        self.pool = pool
        self.mastery = mastery or MasteryDao()
        self.attempts = attempts or AttemptDao()
        self.notes = notes or NoteDao()

    def mastery_map(self, course_id: str) -> dict[str, MasteryEntity]:
        with self.pool.connection() as conn:
            records = self.mastery.list_by_course(conn, course_id)
        return {record.concept_id: record for record in records}

    def mastery_state(self, course_id: str, concept_id: str) -> str:
        record = self.mastery_map(course_id).get(concept_id)
        return record.state if record else "untouched"

    def set_mastery(
        self, course_id: str, concept_id: str, state: str, evidence: dict[str, Any] | None = None
    ) -> MasteryEntity:
        now = utc_now()
        with self.pool.connection() as conn:
            self.mastery.upsert(
                conn,
                {
                    "course_id": course_id,
                    "concept_id": concept_id,
                    "state": state,
                    "evidence": evidence or {},
                    "updated_at": now,
                },
            )
            record = self.mastery.find_one(conn, {"course_id": course_id, "concept_id": concept_id})
        if record is None:
            raise RuntimeError(f"mastery upsert did not persist: {course_id}/{concept_id}")
        return record

    def record_attempt(
        self,
        session_id: str | None,
        course_id: str,
        problem_id: str,
        submission: dict[str, Any],
        correct: bool | None,
        passed: list[str] | None = None,
        failed: list[str] | None = None,
    ) -> AttemptEntity:
        entity = AttemptEntity(
            id=None,
            session_id=session_id,
            course_id=course_id,
            problem_id=problem_id,
            submission=submission,
            correct=correct,
            passed=passed or [],
            failed=failed or [],
            created_at=utc_now(),
        )
        with self.pool.connection() as conn:
            new_id = self.attempts.insert(conn, entity.to_row())
        return replace(entity, id=new_id)

    def recent_attempts(self, course_id: str, limit: int = 50) -> list[AttemptEntity]:
        with self.pool.connection() as conn:
            return self.attempts.list_recent(conn, course_id, limit)

    def attempts_for_problems(
        self, course_id: str, problem_ids: list[str], limit: int = 200
    ) -> list[AttemptEntity]:
        with self.pool.connection() as conn:
            return self.attempts.list_by_problems(conn, course_id, problem_ids, limit)

    def session_attempts(self, session_id: str, course_id: str) -> list[AttemptEntity]:
        with self.pool.connection() as conn:
            return self.attempts.list_by_session(conn, session_id, course_id)

    def problem_attempts(self, course_id: str, problem_id: str, limit: int = 20) -> list[AttemptEntity]:
        with self.pool.connection() as conn:
            return self.attempts.list_by_problem(conn, course_id, problem_id, limit)

    def seen_problems(self, course_id: str) -> set[str]:
        with self.pool.connection() as conn:
            return self.attempts.distinct_problem_ids(conn, course_id)

    def add_note(self, session_id: str | None, course_id: str, note: str) -> StudyNoteEntity:
        entity = StudyNoteEntity(
            id=None,
            session_id=session_id,
            course_id=course_id,
            note=note,
            created_at=utc_now(),
        )
        with self.pool.connection() as conn:
            new_id = self.notes.insert(conn, entity.to_row())
        return replace(entity, id=new_id)

    def recent_notes(self, course_id: str, limit: int = 20) -> list[StudyNoteEntity]:
        with self.pool.connection() as conn:
            return self.notes.list_recent(conn, course_id, limit)
