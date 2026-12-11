from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import pytest

from server.db import Database
from server.db.entity import Column, Entity
from server.db.pool import ConnectionPool, DbError
from server.db.schema import SchemaError, validate_entity

EXPECTED_TABLES = {
    "sessions",
    "messages",
    "mastery",
    "attempts",
    "study_notes",
    "notebook_entries",
    "llm_calls",
    "settings",
    "schema_versions",
}


def test_migrate_is_idempotent(db: Database) -> None:
    report = db.migrate()
    assert report.changed is False
    assert report.created_tables == []
    assert report.added_columns == []


def test_schema_records_version(db: Database) -> None:
    with db.pool.connection() as conn:
        row = conn.fetch_one("SELECT checksum, entity_count FROM schema_versions WHERE id = 1")
        tables = {
            item["TABLE_NAME"]
            for item in conn.fetch_all(
                "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE()"
            )
        }
    assert row["checksum"] == db.schema.checksum()
    assert int(row["entity_count"]) == 8
    assert tables == EXPECTED_TABLES


def test_session_roundtrip(db: Database) -> None:
    created = db.sessions.create("s-1", "linalg", "线性代数")
    assert created.id == "s-1"
    fetched = db.sessions.get("s-1")
    assert fetched is not None
    assert fetched.title == "线性代数"
    assert [item.id for item in db.sessions.find_all("linalg")] == ["s-1"]
    assert db.sessions.find_all("other") == []
    assert db.sessions.delete("s-1") is True
    assert db.sessions.get("s-1") is None
    assert db.sessions.delete("s-1") is False


def test_transcript_append_and_summary(db: Database) -> None:
    db.sessions.create("s-2", "linalg")
    first = db.transcript.append("s-2", "user", "你好", {"role": "user", "content": "你好"})
    second = db.transcript.append("s-2", "assistant", "开始", {"role": "assistant", "content": "开始"})
    assert first < second
    assert [item.role for item in db.transcript.history("s-2")] == ["user", "assistant"]
    db.transcript.activate_summary("s-2", second)
    session = db.sessions.get("s-2")
    assert session.active_summary_message_id == second
    assert db.transcript.get(second).role == "summary"


def test_session_listing_metadata(db: Database) -> None:
    db.sessions.create("s-6", "linalg", "线性代数")
    db.transcript.append("s-6", "user", "讲讲消元", {"role": "user", "content": "讲讲消元"})
    db.transcript.append("s-6", "assistant", "好的", {"role": "assistant", "content": "好的"})
    db.transcript.append("s-6", "tool", '{"ok":true}', {"role": "tool"}, tool_name="concept_get")
    db.sessions.create("s-7", "linalg", "线性代数")
    assert db.transcript.counts() == {"s-6": 2}
    assert db.transcript.counts(["s-7"]) == {}
    assert db.transcript.previews() == {"s-6": "讲讲消元"}
    db.sessions.rename("s-6", "消元入门")
    assert db.sessions.get("s-6").title == "消元入门"


def test_message_cascade_delete(db: Database) -> None:
    db.sessions.create("s-3", "linalg")
    db.transcript.append("s-3", "user", "x", {"role": "user", "content": "x"})
    with db.pool.connection() as conn:
        conn.execute("DELETE FROM `sessions` WHERE `id` = %s", ("s-3",))
    assert db.transcript.history("s-3") == []


def test_mastery_upsert(db: Database) -> None:
    first = db.progress.set_mastery("linalg", "elimination", "heard", {"source": "lecture-2"})
    assert first.state == "heard"
    second = db.progress.set_mastery("linalg", "elimination", "solve", {"attempts": 3})
    assert second.state == "solve"
    assert db.progress.mastery_state("linalg", "elimination") == "solve"
    assert db.progress.mastery_state("linalg", "missing") == "untouched"
    assert len(db.progress.mastery_map("linalg")) == 1


def test_attempts_and_seen_problems(db: Database) -> None:
    db.sessions.create("s-4", "linalg")
    attempt = db.progress.record_attempt(
        "s-4", "linalg", "vectors-001", {"type": "compute", "expr": "[5,3]"}, True, ["答案正确"], []
    )
    assert attempt.id is not None
    assert attempt.correct is True
    assert attempt.passed == ["答案正确"]
    assert db.progress.problem_attempts("linalg", "vectors-001")[0].id == attempt.id
    assert db.progress.session_attempts("s-4", "linalg")[0].id == attempt.id
    assert db.progress.attempts_for_problems("linalg", ["vectors-001"])[0].id == attempt.id
    assert db.progress.attempts_for_problems("linalg", ["vectors-001"])[0].correct is True
    assert db.progress.attempts_for_problems("linalg", []) == []


def test_cost_summary_buckets(db: Database) -> None:
    db.billing.record_call(None, "r1", "chat", "deepseek-chat", 1_000_000, 0, 0, 1.0, 1.0, False, 10)
    db.billing.record_call(None, "r2", "chat", "deepseek-chat", 0, 1_000_000, 0, 1.0, 1.0, False, 10)
    summary = db.billing.summary()
    assert summary["calls"] == 2
    assert summary["total"] == pytest.approx(2.0)
    assert summary["today"] == pytest.approx(2.0)
    assert summary["month"] == pytest.approx(2.0)
    assert summary["tokens_in"] == 1_000_000
    assert summary["tokens_out"] == 1_000_000
    assert summary["estimated_calls"] == 0


def test_settings_repository(db: Database) -> None:
    db.settings.put("llm.model", "deepseek-reasoner")
    assert db.settings.load(["llm.model"]) == {"llm.model": "deepseek-reasoner"}
    db.settings.put("llm.model", "deepseek-chat")
    assert db.settings.all()["llm.model"] == "deepseek-chat"
    db.settings.remove("llm.model")
    assert db.settings.load(["llm.model"]) == {}


def test_note_repository(db: Database) -> None:
    db.sessions.create("s-5", "linalg")
    db.progress.add_note("s-5", "linalg", "明天复习投影")
    notes = db.progress.recent_notes("linalg")
    assert notes[0].note == "明天复习投影"


def test_session_delete_keeps_progress_and_billing(db: Database) -> None:
    db.sessions.create("s-8", "linalg")
    db.transcript.append("s-8", "user", "你好", {"role": "user", "content": "你好"})
    db.progress.record_attempt("s-8", "linalg", "vectors-001", {"type": "compute", "expr": "[5,3]"}, True)
    db.progress.add_note("s-8", "linalg", "备注")
    db.billing.record_call("s-8", "r8", "chat", "deepseek-chat", 10, 5, 0, 1.0, 1.0, False, 8)
    assert db.sessions.delete("s-8") is True
    assert db.transcript.history("s-8") == []
    assert db.progress.recent_attempts("linalg")[0].session_id is None
    assert db.progress.recent_notes("linalg")[0].session_id is None
    assert db.billing.session_calls("s-8") == []
    assert db.billing.summary()["calls"] == 1


def test_pool_closed_rejects_acquire(db_config) -> None:
    pool = ConnectionPool(db_config)
    with pool.connection() as conn:
        assert conn.fetch_value("SELECT 1") == 1
    pool.close()
    with pytest.raises(DbError):
        pool.acquire()


def test_migrate_restores_missing_foreign_key(db: Database) -> None:
    with db.pool.connection() as conn:
        conn.execute("ALTER TABLE `attempts` DROP FOREIGN KEY `fk_attempts_session_id`")
        conn.execute("DELETE FROM `schema_versions` WHERE id = 1")
    report = db.migrate()
    assert "attempts.session_id" in report.added_foreign_keys
    with db.pool.connection() as conn:
        names = {
            str(item["CONSTRAINT_NAME"])
            for item in conn.fetch_all(
                "SELECT CONSTRAINT_NAME FROM information_schema.KEY_COLUMN_USAGE "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'attempts' AND REFERENCED_TABLE_NAME IS NOT NULL"
            )
        }
    assert "fk_attempts_session_id" in names


def test_entity_validation_rejects_field_mismatch() -> None:
    @dataclass
    class Broken(Entity):
        __table__: ClassVar[str] = "broken"
        __columns__: ClassVar[tuple[Column, ...]] = (Column("id", "BIGINT", primary_key=True),)

        id: int
        extra: str

    with pytest.raises(SchemaError):
        validate_entity(Broken)


def test_notebook_entries_roundtrip(db: Database) -> None:
    db.sessions.create("s-note", "linalg")
    first = db.notebook.create("linalg", "elimination", "s-note", "消元草稿", "第二行减第一行")
    assert first.id is not None
    assert first.title == "消元草稿"
    assert first.session_id == "s-note"
    assert [item.id for item in db.notebook.list("linalg", "elimination")] == [first.id]
    assert db.notebook.list("linalg", "vectors-and-linear-equations") == []
    assert [item.id for item in db.notebook.list("linalg")] == [first.id]
    updated = db.notebook.update(first.id, "消元草稿", "第二行减去第一行的 1/2")
    assert updated is not None
    assert updated.body.endswith("1/2")
    assert updated.updated_at >= first.updated_at
    assert db.notebook.get(first.id).title == "消元草稿"
    assert db.notebook.delete(first.id) is True
    assert db.notebook.get(first.id) is None
    assert db.notebook.delete(first.id) is False


def test_notebook_survives_session_delete(db: Database) -> None:
    db.sessions.create("s-nb", "linalg")
    entry = db.notebook.create("linalg", None, "s-nb", "课程级草稿", "内容")
    assert db.sessions.delete("s-nb") is True
    kept = db.notebook.get(entry.id)
    assert kept is not None
    assert kept.session_id is None
    assert kept.title == "课程级草稿"
