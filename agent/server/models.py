from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

ProblemType = Literal["compute", "choice", "judge", "proof", "freeform"]
AnswerKind = Literal["scalar", "vector", "matrix"]
MasteryState = Literal["untouched", "heard", "solve", "prove", "transfer"]


MASTERY_ORDER: tuple[MasteryState, ...] = ("untouched", "heard", "solve", "prove", "transfer")


@dataclass(frozen=True)
class SourceRef:
    kind: str
    resource: str
    lecture: int | None = None
    page: int | None = None
    chapter: str | None = None
    start: str | None = None
    url: str | None = None

    def to_dict(self) -> dict:
        return {
            key: value
            for key, value in {
                "kind": self.kind,
                "resource": self.resource,
                "lecture": self.lecture,
                "page": self.page,
                "chapter": self.chapter,
                "start": self.start,
                "url": self.url,
            }.items()
            if value is not None
        }


@dataclass(frozen=True)
class Concept:
    id: str
    name: str
    name_en: str | None
    module: str
    prereq: tuple[str, ...]
    sources: tuple[SourceRef, ...]
    difficulty: int
    sections: dict[str, str]
    review: str = "pending"

    def section_text(self, max_chars: int = 12000) -> tuple[str, bool, list[str]]:
        blocks = []
        omitted = []
        used = 0
        for name, content in self.sections.items():
            block = f"## {name}\n\n{content}"
            if used + len(block) > max_chars:
                omitted.append(name)
                continue
            blocks.append(block)
            used += len(block)
        return "\n\n".join(blocks), bool(omitted), omitted


@dataclass(frozen=True)
class Problem:
    id: str
    concept_id: str
    type: ProblemType
    difficulty: int
    stem: str
    options: tuple[str, ...] = ()
    answer: str | int | bool | None = None
    answer_kind: AnswerKind | None = None
    answer_expr: str | None = None
    tolerance: dict[str, float] | None = None
    verify_expr: str | None = None
    verify_expect: str | None = None
    rubric: tuple[str, ...] = ()
    transfer: bool = False
    preview: bool = False
    sources: tuple[SourceRef, ...] = ()
    review: str = "pending"
    review_note: str | None = None

    def public(self) -> dict:
        return {
            "id": self.id,
            "concept_id": self.concept_id,
            "type": self.type,
            "difficulty": self.difficulty,
            "stem": self.stem,
            "options": list(self.options),
        }


@dataclass(frozen=True)
class EntryCheck:
    concept_id: str
    required_state: MasteryState


@dataclass(frozen=True)
class Module:
    id: str
    title: str
    concepts: tuple[str, ...]
    entry_check: tuple[EntryCheck, ...]
    exit_criteria: tuple[str, ...]


@dataclass(frozen=True)
class CourseMeta:
    schema_version: int
    id: str
    title: str
    domain: str
    status: str
    problem_types: tuple[str, ...]
    verifiers: tuple[str, ...]
    sources_required: bool
    license: str
    language: str = "zh"
    title_en: str | None = None
    source_course: str | None = None
    min_problems_per_concept: int = 6
    strict_exempt: tuple[str, ...] = ()


@dataclass(frozen=True)
class Lecture:
    n: int
    resource: str
    section: str | None
    title: str
    title_zh: str | None
    summary: str | None
    problem: str | None
    solution: str | None
    transcript: str | None
    video_id: str | None
    transcript_pdf: str | None = None

    def to_dict(self) -> dict:
        return {
            "n": self.n,
            "resource": self.resource,
            "section": self.section,
            "title": self.title,
            "title_zh": self.title_zh,
            "summary": self.summary,
            "problem": self.problem,
            "solution": self.solution,
            "transcript": self.transcript,
            "transcript_pdf": self.transcript_pdf,
            "video_id": self.video_id,
        }


@dataclass(frozen=True)
class GlossaryTerm:
    term: str
    definition: str
    introduced_at: str | None = None
    assumed: bool = False
    aliases: tuple[str, ...] = ()
    example: str | None = None

    def names(self) -> tuple[str, ...]:
        return (self.term, *self.aliases)

    def to_dict(self) -> dict:
        return {
            "term": self.term,
            "definition": self.definition,
            "introduced_at": self.introduced_at,
            "assumed": self.assumed,
            "aliases": list(self.aliases),
            "example": self.example,
        }


@dataclass(frozen=True)
class CourseIndex:
    root: Path
    meta: CourseMeta
    modules: tuple[Module, ...]
    concepts: dict[str, Concept]
    problems: dict[str, Problem]
    prereq_edges: dict[str, tuple[str, ...]]
    search_corpus: tuple[tuple[str, str], ...] = field(default_factory=tuple)
    lectures: dict[tuple[str, int], Lecture] = field(default_factory=dict)
    glossary: tuple[GlossaryTerm, ...] = field(default_factory=tuple)
    problem_blockers: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def module_order(self) -> list[str]:
        return [concept_id for module in self.modules for concept_id in module.concepts]

    def concept(self, concept_id: str) -> Concept:
        return self.concepts[concept_id]

    def problem(self, problem_id: str) -> Problem:
        return self.problems[problem_id]


@dataclass(frozen=True)
class CourseBrief:
    id: str
    title: str
    status: str
    domain: str
