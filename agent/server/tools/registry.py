from __future__ import annotations

import asyncio
import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from ..db import Database
from ..db.clock import iso, to_utc
from ..llm_proxy import LlmProxy
from ..loader import mentions_term
from ..models import MASTERY_ORDER, CourseIndex, Problem
from .grading import ComputeError, compare_values_async


class ToolError(RuntimeError):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def _schema(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


COURSE_ID = {"type": "string", "description": "课程 id"}

QUESTION_MARKS = (
    "？",
    "?",
    "为什么",
    "怎么",
    "如何",
    "哪里",
    "哪儿",
    "是否",
    "是不是",
    "能不能",
    "可不可以",
    "吗",
)


def _asks_question(text: str) -> bool:
    body = (text or "").strip()
    if not body:
        return False
    return any(mark in body for mark in QUESTION_MARKS)


ROUND_HANDOFF = {
    1: "这一段里如果有还不清楚的词，告诉我哪一个，我先讲那一个。",
    2: "这个例子里你跟到哪一步，哪一步开始吃力，告诉我。",
}


def _closed_rounds(rows: list[Any], course_id: str, concept_id: str) -> set[int]:
    closed: set[int] = set()
    for row in rows:
        if row.role != "tool" or row.tool_name != "lesson_round":
            continue
        args = row.tool_args or {}
        if args.get("course_id") != course_id or args.get("concept_id") != concept_id:
            continue
        payload = json.loads(row.content or "{}")
        if payload.get("due") is True:
            closed.add(int(args.get("round", 0)))
    return closed


def _last_user_text(rows: list[Any]) -> str:
    for row in reversed(rows):
        if row.role == "user":
            return row.content or ""
    return ""


class ToolBox:
    def __init__(
        self,
        indexes: dict[str, CourseIndex],
        db: Database,
        llm: LlmProxy,
        max_result_chars: int = 12000,
        rubric_prompt_path: Path | None = None,
    ):
        self.indexes = indexes
        self.db = db
        self.llm = llm
        self.max_result_chars = max_result_chars
        prompt_dir = Path(__file__).resolve().parent.parent / "prompts"
        prompt_path = rubric_prompt_path or prompt_dir / "rubric.md"
        self.rubric_prompt = prompt_path.read_text(encoding="utf-8")
        self.grader_prompt = (prompt_dir / "grader.md").read_text(encoding="utf-8")

    def schemas(self) -> list[dict]:
        return [
            _schema("course_list", "列出可用课程。", {}, []),
            _schema(
                "course_outline",
                "返回课程模块、概念与当前掌握状态。",
                {"course_id": COURSE_ID},
                ["course_id"],
            ),
            _schema(
                "concept_get",
                "读取概念正文、前置概念与来源。",
                {"course_id": COURSE_ID, "concept_id": {"type": "string"}},
                ["course_id", "concept_id"],
            ),
            _schema(
                "concept_prereq_chain",
                "返回概念前置闭包的拓扑序，教学前先检查。",
                {"course_id": COURSE_ID, "concept_id": {"type": "string"}},
                ["course_id", "concept_id"],
            ),
            _schema(
                "lesson_plan",
                "开课前取备课清单：前置概念及其掌握状态、本课用到的术语分组（本课新定义、需要回顾、尚未学过、超出课程的基础、超前出现），以及正文段落顺序。",
                {"course_id": COURSE_ID, "concept_id": {"type": "string"}},
                ["course_id", "concept_id"],
            ),
            _schema(
                "concept_search",
                "按子串搜索概念标题与正文。",
                {
                    "course_id": COURSE_ID,
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                ["course_id", "query"],
            ),
            _schema(
                "lesson_round",
                "一轮讲完时取这一轮结尾的交接问句。round 填刚讲完的那一轮。第三轮必须带 stuck_points，写这两轮里最容易卡住的两个具体位置。返回 due 为真时把 handoff 原样作为这条消息的最后一句发出，然后停下等学生；due 为假时这条消息以讲解内容结束，不写任何问句。",
                {
                    "course_id": COURSE_ID,
                    "concept_id": {"type": "string"},
                    "round": {"type": "integer", "minimum": 1, "maximum": 3},
                    "stuck_points": {"type": "array", "items": {"type": "string"}},
                },
                ["course_id", "concept_id", "round"],
            ),
            _schema(
                "source_locate",
                "返回概念的原始资料位置。",
                {"course_id": COURSE_ID, "concept_id": {"type": "string"}},
                ["course_id", "concept_id"],
            ),
            _schema(
                "problem_pick",
                "按概念、题型和难度取题，默认优先未做过的题。",
                {
                    "course_id": COURSE_ID,
                    "concept_id": {"type": "string"},
                    "type": {"type": "string", "enum": ["compute", "choice", "judge", "proof", "freeform"]},
                    "difficulty": {"type": "integer", "minimum": 1, "maximum": 5},
                    "n": {"type": "integer", "minimum": 1, "maximum": 5},
                    "exclude_seen": {"type": "boolean"},
                },
                ["course_id", "concept_id"],
            ),
            _schema(
                "problem_grade",
                "提交答案并判分。compute 提交 expr，choice 提交 index，judge 提交 value，proof 与 freeform 提交 text。同一份答案重复提交会返回上一次的判分结果；确需重新判分时把 regrade 设为 true。",
                {
                    "course_id": COURSE_ID,
                    "problem_id": {"type": "string"},
                    "answer": {"type": "object", "additionalProperties": True},
                    "regrade": {"type": "boolean"},
                },
                ["course_id", "problem_id", "answer"],
            ),
            _schema(
                "verify_compute",
                "验证讲解中的具体算例。expr 与 expect 都写 SymPy 表达式：矩阵写成 [[1,2],[3,4]]，矩阵乘法用 * 或 @，指数用 **，数值用分数。返回里回传 expr 与 expect，讲解时照它把这一步的算式完整写给学生。",
                {
                    "course_id": COURSE_ID,
                    "expr": {"type": "string"},
                    "expect": {"type": "string"},
                    "kind": {"type": "string", "enum": ["scalar", "vector", "matrix"]},
                },
                ["course_id", "expr", "expect"],
            ),
            _schema("progress_get", "返回课程全部概念的掌握状态。", {"course_id": COURSE_ID}, ["course_id"]),
            _schema(
                "progress_update",
                "申请修改掌握状态。宿主会从作答记录重新核验升级条件。",
                {
                    "course_id": COURSE_ID,
                    "concept_id": {"type": "string"},
                    "state": {"type": "string", "enum": ["heard", "solve", "prove", "transfer"]},
                    "evidence": {"type": "object", "additionalProperties": True},
                },
                ["course_id", "concept_id", "state"],
            ),
            _schema(
                "session_note",
                "记录一条学习备注。",
                {"course_id": COURSE_ID, "note": {"type": "string"}},
                ["course_id", "note"],
            ),
            _schema(
                "study_notes_get",
                "读取最近的学习备注。",
                {"course_id": COURSE_ID, "limit": {"type": "integer", "minimum": 1, "maximum": 50}},
                ["course_id"],
            ),
            _schema(
                "attempts_recent",
                "读取最近作答记录，可按概念过滤。",
                {
                    "course_id": COURSE_ID,
                    "concept_id": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 50},
                },
                ["course_id"],
            ),
        ]

    def _index(self, course_id: str) -> CourseIndex:
        if course_id not in self.indexes:
            available = ", ".join(sorted(self.indexes)) or "none"
            raise ToolError("COURSE_NOT_FOUND", f"unknown course: {course_id}; available: {available}")
        return self.indexes[course_id]

    def _trim(self, payload: dict) -> dict:
        encoded = json.dumps(payload, ensure_ascii=False)
        if len(encoded) <= self.max_result_chars:
            return payload
        return {
            "truncated": True,
            "message": f"result exceeded {self.max_result_chars} characters",
            "preview": encoded[: self.max_result_chars],
        }

    async def dispatch(self, name: str, args: dict, session_id: str) -> dict:
        blocking: dict[str, Callable[..., Any]] = {
            "course_list": self._course_list,
            "course_outline": self._course_outline,
            "concept_get": self._concept_get,
            "concept_prereq_chain": self._concept_prereq_chain,
            "lesson_plan": self._lesson_plan,
            "concept_search": self._concept_search,
            "source_locate": self._source_locate,
            "lesson_round": lambda **kw: self._lesson_round(session_id=session_id, **kw),
            "problem_pick": self._problem_pick,
            "progress_get": self._progress_get,
            "progress_update": self._progress_update,
            "session_note": lambda **kw: self._session_note(session_id=session_id, **kw),
            "study_notes_get": self._study_notes_get,
            "attempts_recent": self._attempts_recent,
        }
        awaiting: dict[str, Callable[..., Any]] = {
            "problem_grade": lambda **kw: self._problem_grade(session_id=session_id, **kw),
            "verify_compute": self._verify_compute,
        }
        if name in awaiting:
            result = await awaiting[name](**args)
            return self._trim(result)
        handler = blocking.get(name)
        if not handler:
            raise ToolError("TOOL_NOT_FOUND", f"unknown tool: {name}")
        result = await asyncio.to_thread(handler, **args)
        return self._trim(result)

    def _course_list(self) -> dict:
        return {
            "courses": [
                {
                    "id": index.meta.id,
                    "title": index.meta.title,
                    "status": index.meta.status,
                    "domain": index.meta.domain,
                }
                for index in self.indexes.values()
            ]
        }

    def _course_outline(self, course_id: str) -> dict:
        index = self._index(course_id)
        mastery = self.db.progress.mastery_map(course_id)
        modules = []
        for module in index.modules:
            modules.append(
                {
                    "id": module.id,
                    "title": module.title,
                    "entry_check": [
                        {"concept_id": item.concept_id, "required_state": item.required_state}
                        for item in module.entry_check
                    ],
                    "exit_criteria": list(module.exit_criteria),
                    "concepts": [
                        {
                            "id": concept_id,
                            "name": index.concepts[concept_id].name,
                            "state": mastery[concept_id].state if concept_id in mastery else "untouched",
                        }
                        for concept_id in module.concepts
                    ],
                }
            )
        return {"course_id": course_id, "title": index.meta.title, "status": index.meta.status, "modules": modules}

    def _concept_get(self, course_id: str, concept_id: str) -> dict:
        index = self._index(course_id)
        concept = index.concepts.get(concept_id)
        if not concept:
            raise ToolError("CONCEPT_NOT_FOUND", f"unknown concept: {concept_id}")
        body, truncated, omitted = concept.section_text(self.max_result_chars)
        return {
            "id": concept.id,
            "name": concept.name,
            "name_en": concept.name_en,
            "module": concept.module,
            "prereq": list(concept.prereq),
            "sources": [source.to_dict() for source in concept.sources],
            "difficulty": concept.difficulty,
            "body": body,
            "truncated": truncated,
            "omitted_sections": omitted,
        }

    def _concept_prereq_chain(self, course_id: str, concept_id: str) -> dict:
        index = self._index(course_id)
        if concept_id not in index.concepts:
            raise ToolError("CONCEPT_NOT_FOUND", f"unknown concept: {concept_id}")
        seen: set[str] = set()
        ordered: list[str] = []

        def visit(node: str) -> None:
            for prereq in index.concepts[node].prereq:
                if prereq not in seen:
                    visit(prereq)
            if node not in seen:
                seen.add(node)
                ordered.append(node)

        visit(concept_id)
        ordered.remove(concept_id)
        return {"concept_id": concept_id, "chain": ordered}

    def _lesson_plan(self, course_id: str, concept_id: str) -> dict:
        index = self._index(course_id)
        concept = index.concepts.get(concept_id)
        if not concept:
            raise ToolError("CONCEPT_NOT_FOUND", f"unknown concept: {concept_id}")
        order = index.module_order()
        position = {item: place for place, item in enumerate(order)}
        mastery = self.db.progress.mastery_map(course_id)

        def state_of(node: str) -> str:
            return mastery[node].state if node in mastery else "untouched"

        prereq = []
        for node in concept.prereq:
            state = state_of(node)
            prereq.append(
                {
                    "concept_id": node,
                    "name": index.concepts[node].name,
                    "state": state,
                    "ready": MASTERY_ORDER.index(state) >= MASTERY_ORDER.index("solve"),
                }
            )

        body = concept.section_text(100000)[0]
        new: list[dict] = []
        recap: list[dict] = []
        gap: list[dict] = []
        background: list[dict] = []
        ahead: list[dict] = []
        for item in index.glossary:
            if not mentions_term(body, item, index.glossary):
                continue
            entry = {"term": item.term, "definition": item.definition, "example": item.example}
            if item.assumed:
                background.append(entry)
                continue
            if item.introduced_at == concept_id:
                new.append(entry)
                continue
            entry["from_concept"] = item.introduced_at
            entry["state"] = state_of(item.introduced_at)
            if position[item.introduced_at] < position[concept_id]:
                if entry["state"] == "untouched":
                    gap.append(entry)
                else:
                    recap.append(entry)
            else:
                entry["introduced_at"] = item.introduced_at
                ahead.append(entry)

        return {
            "concept_id": concept_id,
            "name": concept.name,
            "module": concept.module,
            "difficulty": concept.difficulty,
            "state": state_of(concept_id),
            "prereq": prereq,
            "prereq_ready": all(item["ready"] for item in prereq),
            "terms": {
                "new": new,
                "recap": recap,
                "gap": gap,
                "background": background,
                "ahead": ahead,
            },
            "sections": list(concept.sections),
        }

    def _concept_search(self, course_id: str, query: str, limit: int = 5) -> dict:
        index = self._index(course_id)
        needle = query.casefold()
        title_hits = []
        body_hits = []
        for concept_id, text in index.search_corpus:
            concept = index.concepts[concept_id]
            if needle in (concept.name + " " + (concept.name_en or "")).casefold():
                title_hits.append({"concept_id": concept_id, "name": concept.name, "snippet": concept.name})
            elif needle in text.casefold():
                position = text.casefold().find(needle)
                snippet = text[max(0, position - 40) : position + 80]
                body_hits.append({"concept_id": concept_id, "name": concept.name, "snippet": snippet})
        return {"hits": (title_hits + body_hits)[: min(max(limit, 1), 10)]}

    def _source_locate(self, course_id: str, concept_id: str) -> dict:
        index = self._index(course_id)
        concept = index.concepts.get(concept_id)
        if not concept:
            raise ToolError("CONCEPT_NOT_FOUND", f"unknown concept: {concept_id}")
        sources = []
        for source in concept.sources:
            item = source.to_dict()
            lecture = (
                index.lectures.get((source.resource, source.lecture)) if source.lecture is not None else None
            )
            if lecture is not None:
                item["lecture_detail"] = lecture.to_dict()
            sources.append(item)
        return {"concept_id": concept_id, "sources": sources}

    def _lesson_round(
        self,
        session_id: str,
        course_id: str,
        concept_id: str,
        round: int,
        stuck_points: list[str] | None = None,
    ) -> dict:
        index = self._index(course_id)
        if concept_id not in index.concepts:
            raise ToolError("CONCEPT_NOT_FOUND", f"unknown concept: {concept_id}")
        rows = self.db.transcript.history(session_id)
        if _asks_question(_last_user_text(rows)):
            return {
                "due": False,
                "round": round,
                "reason": "学生这一条是提问，这一条消息只回答问题，结尾不交还问句",
            }
        closed = _closed_rounds(rows, course_id, concept_id)
        if round in closed:
            return {"due": False, "round": round, "reason": "这一轮已经交还过问句，不再重复"}
        missing = [item for item in range(1, round) if item not in closed]
        if missing:
            return {
                "due": False,
                "round": round,
                "reason": f"第 {missing[0]} 轮还没有交还问句，先把那一轮讲完",
            }
        if round == 3:
            points = [str(item).strip() for item in (stuck_points or []) if str(item).strip()]
            if len(points) != 2:
                raise ToolError("STUCK_POINTS_REQUIRED", "第三轮交还需要两个具体卡点")
            handoff = f"这两轮里最容易卡住的是{points[0]}和{points[1]}。这两处是否需要我再拆一遍，还有哪里没说清？"
        else:
            handoff = ROUND_HANDOFF[round]
        return {"due": True, "round": round, "handoff": handoff}

    def _seen_problems(self, course_id: str, concept_id: str) -> set[str]:
        floor = self._reset_floor(course_id, concept_id)
        return {attempt.problem_id for attempt, _ in self._concept_attempts(course_id, concept_id, since=floor)}

    def _problem_pick(
        self,
        course_id: str,
        concept_id: str,
        type: str | None = None,
        difficulty: int | None = None,
        n: int = 3,
        exclude_seen: bool = True,
    ) -> dict:
        self._index(course_id)
        blockers = self.indexes[course_id].problem_blockers
        concept_problems = [
            item for item in self.indexes[course_id].problems.values() if item.concept_id == concept_id
        ]
        blocked = [item for item in concept_problems if item.id in blockers]
        available = [item for item in concept_problems if item.id not in blockers]
        problems = available
        if type:
            problems = [item for item in problems if item.type == type]
        if difficulty:
            problems = [item for item in problems if item.difficulty == difficulty]
        seen = self._seen_problems(course_id, concept_id) if exclude_seen else set()
        unseen = [item for item in problems if item.id not in seen]
        chosen = (unseen or problems)[: min(max(n, 1), 5)]
        by_type: dict[str, int] = {}
        for item in available:
            by_type[item.type] = by_type.get(item.type, 0) + 1
        return {
            "problems": [item.public() for item in chosen],
            "concept_by_type": by_type,
            "unseen_remaining": len(unseen),
            "repeated": bool(problems) and not unseen,
            "blocked": [
                {"id": item.id, "terms": list(blockers[item.id])} for item in blocked
            ],
            "blocked_count": len(blocked),
        }

    def _option_text(self, problem: Problem, index: int) -> str:
        options = list(problem.options)
        if not 0 <= index < len(options):
            raise ToolError("INVALID_SUBMISSION", f"选项下标 {index} 超出范围")
        return f"选项 {index}：{options[index]}"

    def _answer_text(self, problem: Problem, answer: dict) -> str:
        if problem.type == "compute":
            if answer.get("type") != "compute" or not isinstance(answer.get("expr"), str):
                raise ToolError("INVALID_SUBMISSION", "计算题要提交 type=compute 与 expr")
            return answer["expr"]
        if problem.type == "choice":
            if answer.get("type") != "choice" or not isinstance(answer.get("index"), int):
                raise ToolError("INVALID_SUBMISSION", "选择题要提交 type=choice 与 index")
            return self._option_text(problem, answer["index"])
        if answer.get("type") != "judge" or not isinstance(answer.get("value"), bool):
            raise ToolError("INVALID_SUBMISSION", "判断题要提交 type=judge 与 value")
        return "true" if answer["value"] else "false"

    def _standard_text(self, problem: Problem) -> str:
        if problem.type == "compute":
            return problem.answer_expr or ""
        if problem.type == "choice":
            return self._option_text(problem, int(problem.answer))
        return "true" if problem.answer is True else "false"

    async def _model_grade(self, problem: Problem, answer: dict, session_id: str, level: int) -> dict:
        student = self._answer_text(problem, answer)
        payload = {
            "problem_id": problem.id,
            "type": problem.type,
            "stem": problem.stem,
            "options": list(problem.options),
            "answer_kind": problem.answer_kind,
            "tolerance": problem.tolerance,
            "standard_answer": self._standard_text(problem),
            "student_answer": student,
            "hint_level": level,
        }
        raw = await self.llm.complete(
            [
                {"role": "system", "content": self.grader_prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            purpose="grade",
            session_id=session_id,
        )
        data = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
        correct = data["correct"]
        verdict = data["verdict"]
        summary = str(data["summary"]).strip()
        next_step = str(data["next_step"]).strip()
        detail = str(data.get("detail") or "").strip()
        if not isinstance(correct, bool) or verdict not in {"pass", "fail"}:
            raise ToolError("GRADER_FORMAT", "改卷结论的 correct 与 verdict 不合法")
        if not summary or not next_step:
            raise ToolError("GRADER_FORMAT", "改卷结论缺少 summary 或 next_step")
        return {"correct": correct, "summary": summary, "next_step": next_step, "detail": detail}

    async def _problem_grade(
        self, session_id: str, course_id: str, problem_id: str, answer: dict, regrade: bool = False
    ) -> dict:
        index = self._index(course_id)
        problem = index.problems.get(problem_id)
        if not problem:
            raise ToolError("PROBLEM_NOT_FOUND", f"unknown problem: {problem_id}")
        previous = await asyncio.to_thread(self.db.progress.problem_attempts, course_id, problem.id, 1)
        floor = self._reset_floor(course_id, problem.concept_id)
        stale = bool(floor and previous and to_utc(previous[0].created_at) < floor)
        if (
            previous
            and not regrade
            and not stale
            and previous[0].session_id == session_id
            and previous[0].submission == answer
        ):
            saved = previous[0]
            return {
                "attempt_id": saved.id,
                "correct": saved.correct,
                "repeated": True,
                "detail": "这份答案与上一次提交完全相同，没有重新判分，也不重复上一轮的评语",
                "problem_id": problem.id,
                "stem": problem.stem,
            }
        level = self._hint_level(course_id, problem.id)
        if problem.type in {"proof", "freeform"}:
            if answer.get("type") != problem.type or not isinstance(answer.get("text"), str):
                raise ToolError("INVALID_SUBMISSION", f"{problem.type} submission requires type and text")
            passed, failed, assessment = await self._rubric_check(problem, answer["text"], session_id, level)
            correct = len(passed) >= math.ceil(len(problem.rubric) * 2 / 3)
            attempt = await asyncio.to_thread(
                self.db.progress.record_attempt, session_id, course_id, problem.id, answer, correct, passed, failed
            )
            return {
                "attempt_id": attempt.id,
                "correct": correct,
                "verdict": "pass" if correct else "fail",
                "summary": assessment["summary"],
                "next_step": assessment["next_step"],
                "hint_level": level,
                "problem_id": problem.id,
                "stem": problem.stem,
            }
        graded = await self._model_grade(problem, answer, session_id, level)
        attempt = await asyncio.to_thread(
            self.db.progress.record_attempt,
            session_id,
            course_id,
            problem.id,
            answer,
            graded["correct"],
            [],
            [],
        )
        return {
            "attempt_id": attempt.id,
            "correct": graded["correct"],
            "verdict": "pass" if graded["correct"] else "fail",
            "summary": graded["summary"],
            "next_step": graded["next_step"],
            "detail": graded["detail"],
            "hint_level": level,
            "problem_id": problem.id,
            "stem": problem.stem,
        }

    def _hint_level(self, course_id: str, problem_id: str) -> int:
        floor = self._reset_floor_for_problem(course_id, problem_id)
        attempts = self.db.progress.problem_attempts(course_id, problem_id, 20)
        if floor is not None:
            attempts = [item for item in attempts if to_utc(item.created_at) >= floor]
        return min(len(attempts) + 1, 3)

    def _reset_floor_for_problem(self, course_id: str, problem_id: str) -> datetime | None:
        index = self._index(course_id)
        problem = index.problems.get(problem_id)
        if problem is None:
            return None
        return self._reset_floor(course_id, problem.concept_id)

    async def _rubric_check(
        self, problem: Problem, answer: str, session_id: str, hint_level: int
    ) -> tuple[list[str], list[str], dict]:
        user = json.dumps(
            {"rubric": list(problem.rubric), "student_answer": answer, "hint_level": hint_level},
            ensure_ascii=False,
        )
        raw = await self.llm.complete(
            [{"role": "system", "content": self.rubric_prompt}, {"role": "user", "content": user}],
            purpose="rubric",
            session_id=session_id,
        )
        try:
            data = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
            items = data["items"]
            if not isinstance(items, list):
                raise ValueError("items must be a list")
            seen: dict[int, tuple[str, str]] = {}
            for item in items:
                index = item["index"]
                verdict = item["verdict"]
                if not isinstance(index, int) or not 0 <= index < len(problem.rubric):
                    raise ValueError(f"bad rubric index: {index!r}")
                if verdict not in {"covered", "partial", "missing"}:
                    raise ValueError(f"bad verdict: {verdict!r}")
                seen[index] = (verdict, str(item.get("why") or ""))
            if len(seen) != len(problem.rubric):
                raise ValueError("every rubric item must be judged once")
            summary = str(data.get("summary") or "").strip()
            next_step = str(data.get("next_step") or "").strip()
            if not summary or not next_step:
                raise ValueError("summary and next_step are required")
        except Exception as exc:
            raise ToolError("RUBRIC_FORMAT", f"rubric response is not valid JSON: {exc}") from exc
        passed = [problem.rubric[index] for index in sorted(seen) if seen[index][0] == "covered"]
        failed = [problem.rubric[index] for index in sorted(seen) if seen[index][0] != "covered"]
        return passed, failed, {"summary": summary, "next_step": next_step}

    async def _verify_compute(self, course_id: str, expr: str, expect: str, kind: str = "scalar") -> dict:
        self._index(course_id)
        try:
            result = await compare_values_async(expr, expect, kind)
        except ComputeError as exc:
            raise ToolError("COMPUTE_ERROR", str(exc)) from exc
        return {
            "equal": result.equal,
            "detail": result.detail,
            "expr": expr,
            "expect": expect,
            "kind": kind,
        }

    def _progress_get(self, course_id: str) -> dict:
        index = self._index(course_id)
        records = self.db.progress.mastery_map(course_id)
        evidence: dict[str, dict] = {}
        for concept_id in index.concepts:
            floor = self._reset_floor(course_id, concept_id)
            pairs = self._concept_attempts(course_id, concept_id)
            stale = sum(1 for attempt, _ in pairs if floor and to_utc(attempt.created_at) < floor)
            latest, hardest = self._latest_objective(course_id, concept_id)
            if not latest and not pairs:
                continue
            correct = [problem for attempt, problem in latest.values() if attempt.correct is True]
            evidence[concept_id] = {
                "latest": [
                    {
                        "problem_id": problem_id,
                        "difficulty": problem.difficulty,
                        "correct": bool(attempt.correct),
                    }
                    for problem_id, (attempt, problem) in latest.items()
                ],
                "correct_distinct": len(correct),
                "hardest_difficulty": hardest,
                "hardest_covered": any(problem.difficulty >= hardest for problem in correct),
                "attempts_total": len(pairs),
                "attempts_stale": stale,
                "valid_after_reset": len(pairs) - stale,
            }
        return {
            "concepts": {
                concept_id: (
                    {"state": records[concept_id].state, "evidence": records[concept_id].evidence}
                    if concept_id in records
                    else {"state": "untouched", "evidence": None}
                )
                for concept_id in index.concepts
            },
            "attempts_summary": evidence,
        }

    def _progress_update(self, course_id: str, concept_id: str, state: str, evidence: dict | None = None) -> dict:
        index = self._index(course_id)
        concept = index.concepts.get(concept_id)
        if not concept:
            raise ToolError("CONCEPT_NOT_FOUND", f"unknown concept: {concept_id}")
        if state not in MASTERY_ORDER[1:]:
            raise ToolError("INVALID_STATE", f"invalid target state: {state}")
        current = self.db.progress.mastery_state(course_id, concept_id)
        if MASTERY_ORDER.index(state) <= MASTERY_ORDER.index(current):
            return {
                "state": current,
                "changed": False,
                "reason": "already_at_or_above",
                "detail": f"当前状态已经是 {current}，不需要升级，也不是驳回",
            }
        if index.meta.status == "draft" and state != "heard":
            raise ToolError("DRAFT_COURSE", "draft courses allow heard only")
        if state == "heard" and index.meta.sources_required and not concept.sources:
            raise ToolError("SOURCE_REQUIRED", "concept has no source")
        if not self._upgrade_allowed(course_id, concept_id, state):
            raise ToolError("UPGRADE_NOT_EARNED", f"attempts do not support upgrade to {state}: {self._upgrade_report(course_id, concept_id, state)}")
        previous = self.db.progress.mastery_map(course_id).get(concept_id)
        carry = {}
        if previous is not None and previous.evidence and previous.evidence.get("reset_at"):
            carry = {"reset_at": previous.evidence["reset_at"]}
        record = self.db.progress.set_mastery(course_id, concept_id, state, {**(evidence or {}), **carry})
        return {"state": record.state, "changed": True, "updated_at": iso(record.updated_at)}

    def _reset_floor(self, course_id: str, concept_id: str) -> datetime | None:
        record = self.db.progress.mastery_map(course_id).get(concept_id)
        if record is None or not record.evidence:
            return None
        raw = record.evidence.get("reset_at")
        if not raw:
            return None
        return to_utc(datetime.fromisoformat(str(raw).replace("Z", "+00:00")))

    def _concept_attempts(
        self, course_id: str, concept_id: str, limit: int = 200, since: datetime | None = None
    ) -> list[tuple[Any, Problem]]:
        index = self._index(course_id)
        problem_ids = [
            problem_id
            for problem_id, problem in index.problems.items()
            if problem.concept_id == concept_id
        ]
        attempts = self.db.progress.attempts_for_problems(course_id, problem_ids, limit)
        pairs: list[tuple[Any, Problem]] = []
        for attempt in attempts:
            if since is not None and to_utc(attempt.created_at) < since:
                continue
            problem = index.problems.get(attempt.problem_id)
            if problem is not None:
                pairs.append((attempt, problem))
        return pairs

    def _latest_objective(self, course_id: str, concept_id: str) -> tuple[dict[str, tuple[Any, Problem]], int]:
        index = self._index(course_id)
        blockers = index.problem_blockers
        objective = [
            problem
            for problem in index.problems.values()
            if problem.concept_id == concept_id
            and problem.type in {"compute", "judge"}
            and problem.id not in blockers
        ]
        hardest = max((problem.difficulty for problem in objective), default=0)
        latest: dict[str, tuple[Any, Problem]] = {}
        floor = self._reset_floor(course_id, concept_id)
        for attempt, problem in self._concept_attempts(course_id, concept_id, since=floor):
            if problem.type not in {"compute", "judge"}:
                continue
            latest.setdefault(attempt.problem_id, (attempt, problem))
        return latest, hardest

    def _upgrade_report(self, course_id: str, concept_id: str, state: str) -> str:
        latest, hardest = self._latest_objective(course_id, concept_id)
        if not latest:
            if self._reset_floor(course_id, concept_id) is not None:
                return "no attempt since the student rolled this concept back; new attempts are required"
            return "no compute or judge attempt on this concept yet"
        shown = ", ".join(
            f"{problem_id}={'correct' if attempt.correct else 'wrong'}（难度 {problem.difficulty}）"
            for problem_id, (attempt, problem) in latest.items()
        )
        if state == "solve":
            correct = {pid: pair for pid, pair in latest.items() if pair[0].correct is True}
            needed = 3 - len(correct)
            wrong = [pid for pid, (attempt, _) in latest.items() if not attempt.correct]
            hard_ok = any(problem.difficulty >= hardest for _, problem in correct.values())
            parts = [f"latest result per problem: {shown}"]
            if needed > 0:
                parts.append(f"solve needs three distinct problems whose latest answer is correct, {needed} more required")
            if not hard_ok:
                parts.append(f"and one of them must be at difficulty {hardest}, the hardest objective problem on this concept")
            if wrong:
                parts.append(f"redo one of the wrong ones to update its latest result: {', '.join(wrong)}")
            return "; ".join(parts)
        return f"latest result per problem: {shown}"

    def _upgrade_allowed(self, course_id: str, concept_id: str, state: str) -> bool:
        if state == "heard":
            return True
        if state == "solve":
            latest, hardest = self._latest_objective(course_id, concept_id)
            correct = [problem for attempt, problem in latest.values() if attempt.correct is True]
            if len(correct) < 3:
                return False
            return any(problem.difficulty >= hardest for problem in correct)
        floor = self._reset_floor(course_id, concept_id)
        pairs = self._concept_attempts(course_id, concept_id, since=floor)
        if state == "prove":
            for attempt, problem in pairs:
                if problem.type not in {"proof", "freeform"}:
                    continue
                if len(attempt.passed or []) >= math.ceil(len(problem.rubric) * 2 / 3):
                    return True
            return False
        if state == "transfer":
            for attempt, problem in pairs:
                if not problem.transfer:
                    continue
                if attempt.correct is True:
                    return True
                if problem.type in {"proof", "freeform"}:
                    if len(attempt.passed or []) >= math.ceil(len(problem.rubric) * 2 / 3):
                        return True
            return False
        return False

    def _session_note(self, session_id: str, course_id: str, note: str) -> dict:
        self._index(course_id)
        self.db.progress.add_note(session_id, course_id, note)
        return {"saved": True}

    def _study_notes_get(self, course_id: str, limit: int = 20) -> dict:
        self._index(course_id)
        notes = self.db.progress.recent_notes(course_id, min(max(limit, 1), 50))
        return {
            "notes": [
                {"id": item.id, "note": item.note, "created_at": iso(item.created_at)}
                for item in notes
            ]
        }

    def _attempts_recent(self, course_id: str, concept_id: str | None = None, limit: int = 20) -> dict:
        self._index(course_id)
        items = []
        if concept_id:
            pairs = self._concept_attempts(course_id, concept_id)
        else:
            index = self.indexes[course_id]
            pairs = [
                (attempt, index.problems[attempt.problem_id])
                for attempt in self.db.progress.recent_attempts(course_id, 200)
                if attempt.problem_id in index.problems
            ]
        for attempt, problem in pairs:
            floor = self._reset_floor(course_id, problem.concept_id)
            items.append(
                {
                    "problem_id": attempt.problem_id,
                    "concept_id": problem.concept_id,
                    "correct": attempt.correct,
                    "passed": attempt.passed or [],
                    "failed": attempt.failed or [],
                    "created_at": iso(attempt.created_at),
                    "stale": bool(floor and to_utc(attempt.created_at) < floor),
                }
            )
            if len(items) >= min(max(limit, 1), 50):
                break
        return {"attempts": items}
