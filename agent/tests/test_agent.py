from __future__ import annotations

import asyncio
import json
import time
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from core.loop import CoreLoop
from server.config import load_config
from server.core_client import JsonLinesAdapter
from server.db import Database
from server.db.clock import iso, utc_now
from server.db.entity import MessageEntity
from server.loader import CourseLoadError, load_course, mentions_term
from server.main import _close_open_calls, _turns, create_app
from server.models import GlossaryTerm
from server.tools import ToolBox, ToolError
from server.tools.grading import ComputeError, ComputeTimeout, compare_values


ROOT = Path(__file__).resolve().parent.parent


def test_seed_course_loads() -> None:
    index = load_course(ROOT / "courses" / "linalg")
    assert len(index.concepts) == 32
    assert len(index.problems) == 206
    assert index.meta.status == "ready"
    assert len(index.modules) == 3
    assert len(index.lectures) == 35
    counted: dict[str, int] = {}
    for problem in index.problems.values():
        counted[problem.concept_id] = counted.get(problem.concept_id, 0) + 1
    assert all(count >= 6 for count in counted.values())
    assert set(counted) == set(index.concepts)
    approved = [concept for concept in index.concepts.values() if concept.review == "approved"]
    assert len(approved) == 32
    sourced = [concept for concept in index.concepts.values() if concept.sources]
    assert len(sourced) == 32
    lecture_two = index.lectures[("ocw1806", 2)]
    assert lecture_two.section == "1.2"
    assert lecture_two.summary and lecture_two.summary.endswith("Ses1.2sum.pdf")
    assert lecture_two.solution and lecture_two.solution.endswith("Ses1.2sol.pdf")
    assert lecture_two.transcript_pdf and lecture_two.transcript_pdf.endswith(".pdf")
    assert index.meta.language == "zh"
    assert index.meta.title_en == "Linear Algebra"
    assert index.meta.source_course == "MIT 18.06SC"


def test_source_locate_resolves_lecture_by_resource(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    located = asyncio.run(
        toolbox.dispatch("source_locate", {"course_id": "linalg", "concept_id": "vectors-and-linear-equations"}, "s1")
    )
    details = [item.get("lecture_detail") for item in located["sources"] if item.get("lecture") is not None]
    assert details
    assert all(detail["resource"] == "ocw1806" for detail in details)


def test_verify_compute_echoes_the_expression(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("算例核验不调用模型")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    result = asyncio.run(
        toolbox.dispatch(
            "verify_compute",
            {
                "course_id": "linalg",
                "expr": "[[0,1],[0,0]] * [[0,0],[1,0]]",
                "expect": "[[1,0],[0,0]]",
                "kind": "matrix",
            },
            "s-verify",
        )
    )
    assert result["equal"] is True
    assert result["expr"] == "[[0,1],[0,0]] * [[0,0],[1,0]]", "回传算式，教师照着写给学生"
    assert result["expect"] == "[[1,0],[0,0]]"
    assert result["kind"] == "matrix"


def test_pick_hides_problems_that_need_untouched_concepts(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("取题不调用模型")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    index.problem_blockers["matmul-008"] = ("逆矩阵",)
    index.problem_blockers["matmul-009"] = ("转置",)
    index.problem_blockers["matmul-010"] = ("逆矩阵",)
    picked = asyncio.run(
        toolbox.dispatch(
            "problem_pick",
            {"course_id": "linalg", "concept_id": "matrix-multiplication", "n": 5},
            "s-blocked",
        )
    )
    ids = [item["id"] for item in picked["problems"]]
    assert "matmul-008" not in ids
    assert "matmul-009" not in ids
    assert picked["blocked_count"] == 3
    assert {item["id"] for item in picked["blocked"]} == {"matmul-008", "matmul-009", "matmul-010"}
    latest, hardest = toolbox._latest_objective("linalg", "matrix-multiplication")
    assert hardest == 2, "难度门槛不能算上永远出不来的题"
    assert latest == {}


def test_grading_types_and_guard() -> None:
    assert compare_values("[[4, 4], [10, 13]]", "[[4,4],[10,13]]", "matrix").equal
    assert compare_values("[5,3]", "[5, 3]", "vector").equal
    assert compare_values("1/2", "0.5", "scalar").equal
    assert compare_values("[[1.0001, 2]]", "[[1, 2]]", "matrix", {"absolute": 0.001}).equal
    assert not compare_values("[[1.5, 2]]", "[[1, 2]]", "matrix", {"absolute": 0.001}).equal
    assert compare_values("Matrix([[1,2],[3,4]]) @ Matrix([[1],[1]])", "Matrix([[3],[7]])", "matrix").equal
    try:
        compare_values("__import__('os')", "0", "scalar")
    except ComputeError:
        pass
    else:
        raise AssertionError("unsafe expression accepted")


def test_grading_accepts_semicolon_rows() -> None:
    assert compare_values("4,4;10,13", "[[4,4],[10,13]]", "matrix").equal
    assert compare_values("[[1,2];[3,4]]", "[[1,2],[3,4]]", "matrix").equal
    assert compare_values("(1,2;3,4)", "[[1,2],[3,4]]", "matrix").equal
    assert compare_values("1/2,0;0,1/3", "[[1/2,0],[0,1/3]]", "matrix").equal
    assert compare_values("1 2; 3 4", "[[1,2],[3,4]]", "matrix").equal
    assert not compare_values("4,4;10,12", "[[4,4],[10,13]]", "matrix").equal
    try:
        compare_values("1;__import__('os')", "[[1],[2]]", "matrix")
    except ComputeError:
        pass
    else:
        raise AssertionError("分号写法不能绕过语法白名单")


def test_async_compare_times_out_without_blocking_loop(monkeypatch) -> None:
    import server.tools.grading as grading

    def slow_compare(left, right, kind, tolerance):
        time.sleep(0.3)
        return grading.CompareResult(True, "slow")

    monkeypatch.setattr(grading, "_compare", slow_compare)

    async def scenario() -> tuple[int, float]:
        ticks = 0

        async def ticker() -> None:
            nonlocal ticks
            while True:
                await asyncio.sleep(0.01)
                ticks += 1

        task = asyncio.create_task(ticker())
        started = time.monotonic()
        try:
            result = await grading.compare_values_async("1", "1", "scalar", timeout=5.0)
        finally:
            task.cancel()
        return ticks, time.monotonic() - started

    ticks, elapsed = asyncio.run(scenario())
    assert ticks >= 5
    assert elapsed >= 0.3

    async def slow() -> None:
        await grading.compare_values_async("1", "1", "scalar", timeout=0.05)

    try:
        asyncio.run(slow())
    except ComputeTimeout:
        pass
    else:
        raise AssertionError("timeout was not enforced")


def test_lesson_round_hands_off_once_and_refuses_after_a_question(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("轮次交接不调用模型")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-round", index.meta.id)
    db.transcript.append(session.id, "user", "讲一下消元", {"role": "user", "content": "讲一下消元"})

    def handoff(round: int, **extra) -> dict:
        args = {"course_id": "linalg", "concept_id": "elimination", "round": round, **extra}
        result = asyncio.run(toolbox.dispatch("lesson_round", args, session.id))
        db.transcript.append(
            session.id,
            "tool",
            json.dumps(result, ensure_ascii=False),
            {"role": "tool"},
            tool_name="lesson_round",
            tool_args=args,
        )
        return result

    first = handoff(1)
    assert first["due"] is True
    assert first["handoff"]

    again = handoff(1)
    assert again["due"] is False, "同一轮不重复交还问句"

    skipped = handoff(3, stuck_points=["乘数的位置", "逆矩阵的顺序"])
    assert skipped["due"] is False, "前一轮没交还就不能跳轮"

    second = handoff(2)
    assert second["due"] is True

    third = handoff(3, stuck_points=["乘数的位置", "逆矩阵的顺序"])
    assert third["due"] is True
    assert "乘数的位置" in third["handoff"] and "逆矩阵的顺序" in third["handoff"]

    db.transcript.append(
        session.id, "user", "为什么逆矩阵要倒过来乘？", {"role": "user", "content": "为什么逆矩阵要倒过来乘？"}
    )
    answered = handoff(1)
    assert answered["due"] is False, "学生提问的回合只回答，不交还问句"


def test_lesson_round_needs_two_stuck_points(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("轮次交接不调用模型")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-stuck", index.meta.id)
    db.transcript.append(session.id, "user", "讲一下消元", {"role": "user", "content": "讲一下消元"})
    for round in (1, 2):
        args = {"course_id": "linalg", "concept_id": "elimination", "round": round}
        result = asyncio.run(toolbox.dispatch("lesson_round", args, session.id))
        db.transcript.append(
            session.id,
            "tool",
            json.dumps(result, ensure_ascii=False),
            {"role": "tool"},
            tool_name="lesson_round",
            tool_args=args,
        )
    try:
        asyncio.run(
            toolbox.dispatch(
                "lesson_round",
                {"course_id": "linalg", "concept_id": "elimination", "round": 3, "stuck_points": ["只有一处"]},
                session.id,
            )
        )
    except ToolError as exc:
        assert exc.code == "STUCK_POINTS_REQUIRED"
    else:
        raise AssertionError("第三轮必须给出两个具体卡点")


def test_toolbox_grade_and_attempts(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")
    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")
    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s1", index.meta.id)
    result = asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {
                "course_id": "linalg",
                "problem_id": "vectors-001",
                "answer": {"type": "compute", "expr": "[5, 3]"},
            },
            session.id,
        )
    )
    assert result["correct"] is True
    assert result["problem_id"] == "vectors-001"
    assert "2 乘以向量" in result["stem"]
    attempts = db.progress.recent_attempts("linalg")
    assert attempts[0].problem_id == "vectors-001"
    picked = asyncio.run(
        toolbox.dispatch(
            "problem_pick",
            {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "n": 2},
            session.id,
        )
    )
    assert len(picked["problems"]) == 2


def test_grade_takes_the_semicolon_answer_as_written(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-semicolon", index.meta.id)
    result = asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {
                "course_id": "linalg",
                "problem_id": "matmul-001",
                "answer": {"type": "compute", "expr": "4,4;10,13"},
            },
            session.id,
        )
    )
    assert result["correct"] is True
    assert result["detail"] == "两个矩阵相等"
    saved = db.progress.problem_attempts("linalg", "matmul-001", 1)[0]
    assert saved.submission == {"type": "compute", "expr": "4,4;10,13"}, "作答记录保存学生原话"


def test_rubric_notes_separate_partial_from_missing(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class RubricProxy:
        async def complete(self, *args, **kwargs):
            return json.dumps(
                {
                    "items": [
                        {"index": 0, "verdict": "partial", "why": "提到唯一交点，没写出两式相等"},
                        {"index": 1, "verdict": "missing", "why": "没有把两个表达式相等"},
                        {"index": 2, "verdict": "covered", "why": "用斜率不同说明 x 唯一"},
                    ],
                    "summary": "结论说对了，缺的是把交点与方程组的解对应起来",
                    "next_step": "把两条直线写成 $y=m_1x+b_1$ 与 $y=m_2x+b_2$，发给我",
                },
                ensure_ascii=False,
            )

    toolbox = ToolBox({index.meta.id: index}, db, RubricProxy(), 12000)
    session = db.sessions.create("s-rubric", index.meta.id)
    result = asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {
                "course_id": "linalg",
                "problem_id": "vectors-004",
                "answer": {
                    "type": "proof",
                    "text": "两条直线斜率不同，则它们有唯一的交点，该交点就是方程组的唯一解。",
                },
            },
            session.id,
        )
    )
    assert result["correct"] is False
    assert result["verdict"] == "fail"
    assert result["summary"] == "结论说对了，缺的是把交点与方程组的解对应起来"
    assert result["next_step"].startswith("把两条直线写成")
    assert result["hint_level"] == 1, "第一次卡住只给方向"
    assert set(result) == {
        "attempt_id",
        "correct",
        "verdict",
        "summary",
        "next_step",
        "hint_level",
        "problem_id",
        "stem",
    }
    assert "passed" not in result and "focus" not in result, "工具给结论，教师没有要点清单可念"
    again = asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {
                "course_id": "linalg",
                "problem_id": "vectors-004",
                "answer": {
                    "type": "proof",
                    "text": "两条直线斜率不同，则它们有唯一的交点，该交点就是方程组的唯一解。",
                },
            },
            session.id,
        )
    )
    assert again["repeated"] is True
    assert again["attempt_id"] == result["attempt_id"]
    assert "summary" not in again and "focus" not in again, "重复提交不带评语"
    assert len(db.progress.problem_attempts("linalg", "vectors-004")) == 1
    fresh = asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {
                "course_id": "linalg",
                "problem_id": "vectors-004",
                "answer": {
                    "type": "proof",
                    "text": "两条直线斜率不同，则它们有唯一的交点，该交点就是方程组的唯一解。",
                },
                "regrade": True,
            },
            session.id,
        )
    )
    assert "repeated" not in fresh
    assert fresh["hint_level"] == 2, "同一个题第二次卡住升到下一步"
    assert len(db.progress.problem_attempts("linalg", "vectors-004")) == 2


def test_rollback_makes_done_problems_pickable_again(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-repick", index.meta.id)
    for problem_id, expr in (("vectors-001", "[5, 3]"), ("vectors-002", "2")):
        asyncio.run(
            toolbox.dispatch(
                "problem_grade",
                {"course_id": "linalg", "problem_id": problem_id, "answer": {"type": "compute", "expr": expr}},
                session.id,
            )
        )
    picked = asyncio.run(
        toolbox.dispatch(
            "problem_pick", {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "n": 3}, session.id
        )
    )
    assert "vectors-001" not in {item["id"] for item in picked["problems"]}

    db.progress.set_mastery(
        "linalg",
        "vectors-and-linear-equations",
        "untouched",
        {"source": "student", "reset_from": "solve", "reset_at": iso(utc_now())},
    )
    picked = asyncio.run(
        toolbox.dispatch(
            "problem_pick", {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "n": 3}, session.id
        )
    )
    ids = {item["id"] for item in picked["problems"]}
    assert {"vectors-001", "vectors-002"} <= ids, "回退之后这些题重新算作没做过"
    assert picked["repeated"] is False
    recent = asyncio.run(
        toolbox.dispatch(
            "attempts_recent", {"course_id": "linalg", "concept_id": "vectors-and-linear-equations"}, session.id
        )
    )
    assert recent["attempts"]
    assert all(item["stale"] is True for item in recent["attempts"]), "回退之前的记录仍可查，但标明已失效"
    progress = asyncio.run(toolbox.dispatch("progress_get", {"course_id": "linalg"}, session.id))
    summary = progress["attempts_summary"]["vectors-and-linear-equations"]
    assert summary["attempts_total"] == 2
    assert summary["attempts_stale"] == 2
    assert summary["valid_after_reset"] == 0
    assert summary["latest"] == []


def test_rollback_discards_earlier_attempts_as_evidence(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-reset", index.meta.id)
    answers = [
        ("vectors-001", {"type": "compute", "expr": "[5, 3]"}),
        ("vectors-002", {"type": "compute", "expr": "2"}),
        ("vectors-006", {"type": "compute", "expr": "[5, 1]"}),
    ]

    def answer_all() -> None:
        for problem_id, answer in answers:
            asyncio.run(
                toolbox.dispatch(
                    "problem_grade",
                    {"course_id": "linalg", "problem_id": problem_id, "answer": answer},
                    session.id,
                )
            )

    def request_solve() -> dict:
        return asyncio.run(
            toolbox.dispatch(
                "progress_update",
                {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "state": "solve"},
                session.id,
            )
        )

    answer_all()
    assert request_solve()["changed"] is True

    db.progress.set_mastery(
        "linalg",
        "vectors-and-linear-equations",
        "heard",
        {"source": "student", "reset_from": "solve", "reset_at": iso(utc_now())},
    )
    try:
        request_solve()
    except ToolError as exc:
        assert exc.code == "UPGRADE_NOT_EARNED"
        assert "rolled this concept back" in exc.message
    else:
        raise AssertionError("回退之前的作答记录不应再支持升级")

    answer_all()
    assert request_solve()["changed"] is True


def test_api_mastery_reset_only_allows_a_lower_state(db_config, tmp_path: Path) -> None:
    config = replace(
        load_config(root=ROOT),
        database=db_config,
        data_dir=tmp_path,
        courses_dir=ROOT / "courses",
    )
    database = Database(db_config)
    database.progress.set_mastery("linalg", "elimination", "solve", {})
    app = create_app(config)
    with TestClient(app) as client:
        rejected = client.post(
            "/api/courses/linalg/concepts/elimination/mastery/reset", json={"state": "solve"}
        )
        assert rejected.status_code == 400
        unknown = client.post(
            "/api/courses/linalg/concepts/elimination/mastery/reset", json={"state": "mastered"}
        )
        assert unknown.status_code == 400
        reset = client.post(
            "/api/courses/linalg/concepts/elimination/mastery/reset",
            json={"state": "heard", "reason": "还没完全掌握"},
        )
        assert reset.status_code == 200
        body = reset.json()
        assert body["state"] == "heard"
        assert body["previous"] == "solve"
        assert body["reset_at"]
        outline = client.get("/api/courses/linalg/outline").json()
        states = {
            concept["id"]: concept["state"]
            for module in outline["modules"]
            for concept in module["concepts"]
        }
        assert states["elimination"] == "heard"
        notes = database.progress.recent_notes("linalg", 5)
        assert any("回退到已讲解" in item.note for item in notes)
    database.close()


def test_turns_keep_reasoning_and_tool_results() -> None:
    now = utc_now()
    assistant = MessageEntity(
        id=1,
        session_id="s-trace",
        role="assistant",
        content="",
        tool_name=None,
        tool_args=None,
        tool_call_id=None,
        payload={
            "role": "assistant",
            "content": "",
            "reasoning": "先看课程结构，再取概念正文。",
            "tool_calls": [
                {
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "course_outline", "arguments": "{}"},
                }
            ],
        },
        created_at=now,
    )
    tool = MessageEntity(
        id=2,
        session_id="s-trace",
        role="tool",
        content='{"modules": []}',
        tool_name="course_outline",
        tool_args={},
        tool_call_id="c1",
        payload={"role": "tool", "tool_call_id": "c1", "content": '{"modules": []}'},
        created_at=now,
    )
    turns = _turns([assistant, tool])
    segments = turns[0]["segments"]
    assert [item["type"] for item in segments] == ["reasoning", "tool"]
    assert segments[0]["content"] == "先看课程结构，再取概念正文。"
    assert segments[1]["status"] == "ok"
    assert segments[1]["result"] == '{"modules": []}'
    assert segments[1]["result_truncated"] is False


def test_turns_mark_long_tool_results_as_truncated() -> None:
    now = utc_now()
    assistant = MessageEntity(
        id=1,
        session_id="s-trace",
        role="assistant",
        content="",
        tool_name=None,
        tool_args=None,
        tool_call_id=None,
        payload={
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "concept_get", "arguments": "{}"}}
            ],
        },
        created_at=now,
    )
    tool = MessageEntity(
        id=2,
        session_id="s-trace",
        role="tool",
        content="x" * 5000,
        tool_name="concept_get",
        tool_args={},
        tool_call_id="c1",
        payload={"role": "tool", "tool_call_id": "c1", "content": "x" * 5000},
        created_at=now,
    )
    segment = _turns([assistant, tool])[0]["segments"][0]
    assert len(segment["result"]) == 4000
    assert segment["result_truncated"] is True


def test_lesson_plan_groups_terms_by_where_they_are_taught(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    db.progress.set_mastery("linalg", "vectors-and-linear-equations", "solve", {"note": "test"})
    plan = asyncio.run(
        toolbox.dispatch("lesson_plan", {"course_id": "linalg", "concept_id": "elimination"}, "s-plan")
    )
    assert plan["name"] == "消元"
    assert plan["prereq"][0]["concept_id"] == "vectors-and-linear-equations"
    assert plan["prereq"][0]["ready"] is True
    assert plan["prereq_ready"] is True
    new_terms = {item["term"] for item in plan["terms"]["new"]}
    assert {"增广矩阵", "初等行变换", "主元", "乘数", "回代"} <= new_terms
    every_new = {item["term"]: item for item in plan["terms"]["new"]}
    assert all(item["example"] for item in every_new.values()), "每个新词都带一个带数字的例子"
    assert "\\begin{bmatrix}2&1&5" in every_new["增广矩阵"]["example"]
    recap_terms = {item["term"] for item in plan["terms"]["recap"]}
    assert "矩阵" in recap_terms
    assert "系数矩阵" in recap_terms
    background_terms = {item["term"] for item in plan["terms"]["background"]}
    assert "系数" in background_terms, "课程外的初中基础单独列出，交给教师口头确认"
    assert plan["terms"]["ahead"] == []
    assert plan["terms"]["gap"] == []
    assert plan["sections"][0] == "definition"


def test_lesson_plan_marks_word_from_unlearned_lesson_as_gap(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    plan = asyncio.run(
        toolbox.dispatch("lesson_plan", {"course_id": "linalg", "concept_id": "four-fundamental-subspaces"}, "s-gap")
    )
    gap_terms = {item["term"] for item in plan["terms"]["gap"]}
    assert "维数" in gap_terms
    assert "基础解系" in gap_terms
    assert all(item["state"] == "untouched" for item in plan["terms"]["gap"])
    assert "秩" not in {item["term"] for item in plan["terms"]["new"]}


def test_mentions_term_ignores_longer_terms() -> None:
    glossary = [
        GlossaryTerm(term="基", definition="张成且无关", introduced_at="a"),
        GlossaryTerm(term="基础解系", definition="零空间的解组", introduced_at="b"),
    ]
    assert not mentions_term("基础解系由若干个向量组成", glossary[0], glossary)
    assert mentions_term("一组基张成整个空间", glossary[0], glossary)


def test_loader_rejects_term_used_before_its_lesson(tmp_path: Path) -> None:
    root = tmp_path / "demo"
    (root / "concepts").mkdir(parents=True)
    (root / "problems").mkdir()
    (root / "course.yaml").write_text(
        "\n".join(
            [
                "schema_version: 1",
                "id: demo",
                "title: 示例",
                "domain: math",
                "status: draft",
                "concept_sections: [definition]",
                "problem_types: [compute]",
                "verifiers: [sympy]",
                "sources_required: false",
                "license: MIT",
                "min_problems_per_concept: 0",
            ]
        ),
        encoding="utf-8",
    )
    (root / "curriculum.yaml").write_text(
        "\n".join(
            [
                "modules:",
                "  - id: m1",
                "    title: 模块",
                "    concepts: [one, two]",
                "    entry_check: []",
                "    exit_criteria: [完成]",
            ]
        ),
        encoding="utf-8",
    )
    (root / "sources.yaml").write_text("resources: []\nlectures: []\n", encoding="utf-8")
    for name, title, body in (
        ("one", "第一个", "这里用到秩。"),
        ("two", "第二个", "秩是主元的个数。"),
    ):
        (root / "concepts" / f"{name}.md").write_text(
            "\n".join(
                [
                    "---",
                    f"id: {name}",
                    f"name: {title}",
                    "module: m1",
                    "prereq: []",
                    "sources: []",
                    "difficulty: 1",
                    "---",
                    "",
                    "## definition",
                    "",
                    body,
                ]
            ),
            encoding="utf-8",
        )
    (root / "glossary.yaml").write_text(
        "\n".join(
            [
                "course: demo",
                "terms:",
                "  - term: 秩",
                "    introduced_at: two",
                "    definition: 主元的个数。",
                "    example: 矩阵 [[1,2],[2,4]] 消元后只剩一个主元，秩是 1。",
            ]
        ),
        encoding="utf-8",
    )
    try:
        load_course(root)
    except CourseLoadError as exc:
        assert any("V11 one: uses 秩 before two" in issue for issue in exc.issues), exc.issues
    else:
        raise AssertionError("a term used before its lesson must be rejected")

    (root / "glossary.yaml").write_text(
        "\n".join(
            [
                "course: demo",
                "terms:",
                "  - term: 秩",
                "    introduced_at: two",
                "    definition: 主元的个数。",
            ]
        ),
        encoding="utf-8",
    )
    try:
        load_course(root)
    except CourseLoadError as exc:
        assert any("V14 秩: introduced terms need a worked example" in issue for issue in exc.issues), exc.issues
    else:
        raise AssertionError("an introduced term without a worked example must be rejected")


def test_grade_reports_the_problem_it_judged(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-mismatch", index.meta.id)
    result = asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {
                "course_id": "linalg",
                "problem_id": "vectors-001",
                "answer": {"type": "compute", "expr": "[7, -1]"},
            },
            session.id,
        )
    )
    assert result["correct"] is False
    assert result["problem_id"] == "vectors-001"
    assert result["stem"].startswith("计算 2 乘以向量")
    assert "两个矩阵的元素不相等" in result["detail"]


def test_upgrade_rejection_names_the_latest_result_per_problem(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-upgrade", index.meta.id)
    for problem_id, answer in (
        ("vectors-001", {"type": "compute", "expr": "[5, 3]"}),
        ("vectors-002", {"type": "compute", "expr": "2"}),
        ("vectors-003", {"type": "judge", "value": False}),
    ):
        asyncio.run(
            toolbox.dispatch(
                "problem_grade",
                {"course_id": "linalg", "problem_id": problem_id, "answer": answer},
                session.id,
            )
        )
    try:
        asyncio.run(
            toolbox.dispatch(
                "progress_update",
                {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "state": "solve"},
                session.id,
            )
        )
    except ToolError as exc:
        assert exc.code == "UPGRADE_NOT_EARNED"
        assert "latest result per problem" in exc.message
        assert "vectors-003=wrong" in exc.message
        assert "vectors-001=correct" in exc.message
        assert "redo one of the wrong ones" in exc.message
    else:
        raise AssertionError("upgrade should have been rejected")


def test_redoing_a_wrong_problem_restores_the_evidence(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-redo", index.meta.id)
    for problem_id, answer in (
        ("vectors-001", {"type": "compute", "expr": "[5, 3]"}),
        ("vectors-002", {"type": "compute", "expr": "2"}),
        ("vectors-003", {"type": "judge", "value": False}),
    ):
        asyncio.run(
            toolbox.dispatch(
                "problem_grade",
                {"course_id": "linalg", "problem_id": problem_id, "answer": answer},
                session.id,
            )
        )
    asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {"course_id": "linalg", "problem_id": "vectors-003", "answer": {"type": "judge", "value": True}},
            session.id,
        )
    )
    try:
        asyncio.run(
            toolbox.dispatch(
                "progress_update",
                {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "state": "solve"},
                session.id,
            )
        )
    except ToolError as exc:
        assert exc.code == "UPGRADE_NOT_EARNED"
        assert "difficulty 3" in exc.message
    else:
        raise AssertionError("three easiest problems should not be enough")
    asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {"course_id": "linalg", "problem_id": "vectors-006", "answer": {"type": "compute", "expr": "[5, 1]"}},
            session.id,
        )
    )
    upgraded = asyncio.run(
        toolbox.dispatch(
            "progress_update",
            {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "state": "solve"},
            session.id,
        )
    )
    assert upgraded["changed"] is True
    assert upgraded["state"] == "solve"


def test_progress_get_shows_evidence_summary(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-evidence", index.meta.id)
    asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {"course_id": "linalg", "problem_id": "vectors-001", "answer": {"type": "compute", "expr": "[5, 3]"}},
            session.id,
        )
    )
    progress = asyncio.run(toolbox.dispatch("progress_get", {"course_id": "linalg"}, session.id))
    summary = progress["attempts_summary"]["vectors-and-linear-equations"]
    assert summary["correct_distinct"] == 1
    assert summary["hardest_difficulty"] == 3
    assert summary["hardest_covered"] is False
    assert summary["latest"][0]["problem_id"] == "vectors-001"
    assert summary["latest"][0]["correct"] is True
    assert summary["attempts_total"] == 1
    assert summary["attempts_stale"] == 0
    assert summary["valid_after_reset"] == 1


def test_progress_update_reports_already_reached(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-heard", index.meta.id)
    first = asyncio.run(
        toolbox.dispatch(
            "progress_update",
            {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "state": "heard"},
            session.id,
        )
    )
    assert first["changed"] is True
    again = asyncio.run(
        toolbox.dispatch(
            "progress_update",
            {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "state": "heard"},
            session.id,
        )
    )
    assert again["changed"] is False
    assert again["reason"] == "already_at_or_above"
    assert "不是驳回" in again["detail"]


def test_pick_reports_bank_shape(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-pick-shape", index.meta.id)
    picked = asyncio.run(
        toolbox.dispatch(
            "problem_pick",
            {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "type": "compute", "n": 3},
            session.id,
        )
    )
    assert picked["concept_by_type"]["compute"] == 5
    assert picked["concept_by_type"]["judge"] == 1
    assert picked["unseen_remaining"] >= len(picked["problems"])
    assert picked["repeated"] is False
    bank_ids = {item.id for item in index.problems.values() if item.concept_id == "vectors-and-linear-equations"}
    assert {item["id"] for item in picked["problems"]} <= bank_ids


def test_pick_marks_repeats_once_everything_is_seen(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    session = db.sessions.create("s-pick-repeat", index.meta.id)
    for problem_id, answer in (
        ("vectors-001", {"type": "compute", "expr": "[5, 3]"}),
        ("vectors-002", {"type": "compute", "expr": "2"}),
    ):
        asyncio.run(
            toolbox.dispatch(
                "problem_grade",
                {"course_id": "linalg", "problem_id": problem_id, "answer": answer},
                session.id,
            )
        )
    picked = asyncio.run(
        toolbox.dispatch(
            "problem_pick",
            {"course_id": "linalg", "concept_id": "vectors-and-linear-equations", "type": "judge", "n": 1},
            session.id,
        )
    )
    assert picked["repeated"] is False
    assert picked["problems"][0]["id"] == "vectors-003"


def test_pick_excludes_problems_seen_in_other_sessions(db: Database) -> None:
    index = load_course(ROOT / "courses" / "linalg")

    class DummyProxy:
        async def complete(self, *args, **kwargs):
            raise AssertionError("rubric should not be called")

    toolbox = ToolBox({index.meta.id: index}, db, DummyProxy(), 12000)
    first = db.sessions.create("s-old", index.meta.id)
    second = db.sessions.create("s-new", index.meta.id)
    concept_id = "vectors-and-linear-equations"
    graded = asyncio.run(
        toolbox.dispatch(
            "problem_grade",
            {
                "course_id": "linalg",
                "problem_id": "vectors-001",
                "answer": {"type": "compute", "expr": "[5, 3]"},
            },
            first.id,
        )
    )
    assert graded["correct"] is True
    picked = asyncio.run(
        toolbox.dispatch(
            "problem_pick",
            {"course_id": "linalg", "concept_id": concept_id, "n": 5},
            second.id,
        )
    )
    picked_ids = [item["id"] for item in picked["problems"]]
    assert "vectors-001" not in picked_ids
    recent = asyncio.run(
        toolbox.dispatch(
            "attempts_recent",
            {"course_id": "linalg", "concept_id": concept_id, "limit": 5},
            second.id,
        )
    )
    assert recent["attempts"][0]["problem_id"] == "vectors-001"


def test_api_lifespan_and_outline(db_config, tmp_path: Path) -> None:
    config = replace(
        load_config(root=ROOT),
        database=db_config,
        data_dir=tmp_path,
        courses_dir=ROOT / "courses",
    )
    app = create_app(config)
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        courses = client.get("/api/courses").json()["courses"]
        assert courses[0]["id"] == "linalg"
        outline = client.get("/api/courses/linalg/outline")
        assert outline.status_code == 200
        costs = client.get("/api/costs").json()
        assert costs["calls"] == 0
        assert costs["tokens_in"] == 0
        assert costs["tokens_out"] == 0
        assert costs["estimated_calls"] == 0
        session = client.post("/api/sessions", json={"course_id": "linalg"}).json()
        assert session["course_id"] == "linalg"
        removed = client.delete(f"/api/sessions/{session['id']}")
        assert removed.status_code == 200
        assert removed.json()["deleted"] is True
        assert client.get(f"/api/sessions/{session['id']}/messages").status_code == 404
        assert client.delete(f"/api/sessions/{session['id']}").status_code == 404


def test_notebook_api_roundtrip(db_config, tmp_path: Path) -> None:
    config = replace(
        load_config(root=ROOT),
        database=db_config,
        data_dir=tmp_path,
        courses_dir=ROOT / "courses",
    )
    app = create_app(config)
    with TestClient(app) as client:
        session = client.post("/api/sessions", json={"course_id": "linalg"}).json()
        created = client.post(
            "/api/notebook",
            json={
                "course_id": "linalg",
                "concept_id": "elimination",
                "session_id": session["id"],
                "title": "消元草稿",
                "body": "第二行减去第一行的一半",
            },
        )
        assert created.status_code == 200, created.text
        entry = created.json()
        assert entry["concept_id"] == "elimination"
        assert entry["excerpt"] == "第二行减去第一行的一半"
        listed = client.get("/api/notebook", params={"course_id": "linalg", "concept_id": "elimination"}).json()
        assert [item["id"] for item in listed["entries"]] == [entry["id"]]
        assert "body" not in listed["entries"][0], "列表只给摘要，正文按需取"
        detail = client.get(f"/api/notebook/{entry['id']}").json()
        assert detail["body"] == "第二行减去第一行的一半"
        patched = client.patch(f"/api/notebook/{entry['id']}", json={"body": "第二行减去第一行的 $\\frac{1}{2}$"})
        assert patched.status_code == 200, patched.text
        assert patched.json()["title"] == "消元草稿", "只改正文时标题保持不变"
        assert "\\frac{1}{2}" in patched.json()["body"]
        assert client.post(
            "/api/notebook", json={"course_id": "linalg", "concept_id": "unknown-concept"}
        ).status_code == 400
        assert client.delete(f"/api/notebook/{entry['id']}").status_code == 200
        assert client.get(f"/api/notebook/{entry['id']}").status_code == 404


def test_session_rename_api(db_config, tmp_path: Path) -> None:
    config = replace(
        load_config(root=ROOT),
        database=db_config,
        data_dir=tmp_path,
        courses_dir=ROOT / "courses",
    )
    app = create_app(config)
    with TestClient(app) as client:
        session = client.post("/api/sessions", json={"course_id": "linalg"}).json()
        renamed = client.patch(f"/api/sessions/{session['id']}", json={"title": "  消元复习  "})
        assert renamed.status_code == 200, renamed.text
        assert renamed.json()["title"] == "消元复习", "首尾空白要去掉"
        listed = client.get("/api/sessions", params={"course_id": "linalg"}).json()["sessions"]
        assert listed[0]["title"] == "消元复习"
        assert client.patch(f"/api/sessions/{session['id']}", json={"title": "   "}).status_code == 400
        assert client.patch("/api/sessions/missing-session", json={"title": "改名"}).status_code == 404
        long_title = "长" * 120
        capped = client.patch(f"/api/sessions/{session['id']}", json={"title": long_title})
        assert capped.status_code == 200
        assert len(capped.json()["title"]) == 80


def test_core_loop_tool_round(monkeypatch) -> None:
    responses = [
        {
            "content": "",
            "tool_calls": [
                {"id": "call-1", "name": "concept_get", "arguments": '{"course_id":"linalg","concept_id":"elimination"}'}
            ],
            "prompt_tokens": 10,
            "completion_tokens": 3,
        },
        {"content": "讲解完成", "tool_calls": [], "prompt_tokens": 12, "completion_tokens": 4},
    ]
    events = [{"type": "tool_result", "id": "call-1", "content": "{}", "is_error": False}]
    emitted = []
    loop = CoreLoop(
        {
            "session_id": "s1",
            "api_key": "local",
            "base_url": "http://127.0.0.1:1/v1",
            "tools": [],
            "max_steps": 4,
            "model": "fake",
        },
        emitted.append,
        lambda: events.pop(0),
    )
    monkeypatch.setattr(loop, "_stream_model", lambda: responses.pop(0))
    loop._run_turn()
    types = [event["type"] for event in emitted]
    assert "tool_call" in types
    assert emitted[-1]["type"] == "done"
    assert emitted[-1]["reason"] == "stop"


def test_terminate_kills_core_and_reports_terminated(tmp_path: Path) -> None:
    config = replace(load_config(root=ROOT), data_dir=tmp_path)
    adapter = JsonLinesAdapter(
        config=config,
        session_id="s-term",
        system="",
        tools=[],
        history=[],
        model="fake",
    )

    async def scenario() -> dict:
        await adapter.start()
        assert adapter.process is not None
        assert adapter.process.returncode is None
        await adapter.terminate()
        assert adapter.process.returncode is not None
        return await adapter.next_event()

    event = asyncio.run(scenario())
    assert event["type"] == "terminated"
    assert adapter._reader is None
    assert adapter._stderr is None


def test_close_open_calls_pairs_aborted_tool_calls(db: Database) -> None:
    db.sessions.create("s-abort", "linalg")
    call = {
        "id": "call-9",
        "type": "function",
        "function": {"name": "concept_get", "arguments": '{"course_id":"linalg"}'},
    }
    db.transcript.append(
        "s-abort",
        "assistant",
        "",
        {"role": "assistant", "content": "", "tool_calls": [call]},
    )
    _close_open_calls(db, "s-abort", {"call-9": call})
    rows = db.transcript.history("s-abort")
    tool_rows = [row for row in rows if row.role == "tool"]
    assert len(tool_rows) == 1
    assert tool_rows[0].tool_call_id == "call-9"
    assert tool_rows[0].tool_name == "concept_get"
    assert json.loads(tool_rows[0].content)["error"]["code"] == "ABORTED"
    _close_open_calls(db, "s-abort", {})
    assert len([row for row in db.transcript.history("s-abort") if row.role == "tool"]) == 1
