from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ProblemType = Literal["compute", "choice", "judge", "proof", "freeform"]
AnswerKind = Literal["scalar", "vector", "matrix"]
MasteryState = Literal["untouched", "heard", "solve", "prove", "transfer"]
ReviewState = Literal["pending", "approved"]
Domain = Literal["math", "language", "cs", "other"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Tolerance(StrictModel):
    absolute: float | None = None
    relative: float | None = None

    @model_validator(mode="after")
    def at_least_one(self) -> "Tolerance":
        if self.absolute is None and self.relative is None:
            raise ValueError("tolerance requires absolute or relative")
        if self.absolute is not None and self.absolute < 0:
            raise ValueError("absolute tolerance must be non-negative")
        if self.relative is not None and self.relative < 0:
            raise ValueError("relative tolerance must be non-negative")
        return self


class ComputeSpec(StrictModel):
    kind: Literal["sympy"]
    expr: str = Field(min_length=1, max_length=1000)
    expect: str = Field(min_length=1, max_length=1000)
    tolerance: Tolerance | None = None


class Source(StrictModel):
    kind: Literal["notes", "video", "problem_set", "solution", "book", "web"]
    resource: str = Field(pattern=r"^[a-z0-9-]{2,32}$")
    lecture: int | None = Field(default=None, ge=1)
    page: int | None = Field(default=None, ge=1)
    chapter: str | None = None
    start: str | None = None
    url: str | None = None


class CourseMeta(StrictModel):
    schema_version: Literal[1]
    id: str = Field(pattern=r"^[a-z0-9-]{2,32}$")
    title: str
    title_en: str | None = None
    domain: Domain
    language: str
    status: Literal["draft", "ready"] = "draft"
    concept_sections: list[str] = Field(min_length=1)
    problem_types: list[ProblemType] = Field(min_length=1)
    verifiers: list[str] = Field(default_factory=list)
    sources_required: bool = True
    min_problems_per_concept: int = Field(default=6, ge=3)
    license: str
    source_course: str | None = None
    strict_exempt: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_declarations(self) -> "CourseMeta":
        if len(set(self.concept_sections)) != len(self.concept_sections):
            raise ValueError("concept_sections contains duplicates")
        if len(set(self.problem_types)) != len(self.problem_types):
            raise ValueError("problem_types contains duplicates")
        return self


class ConceptMeta(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]{2,32}$")
    name: str
    name_en: str | None = None
    module: str
    prereq: list[str] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    difficulty: int = Field(default=3, ge=1, le=5)
    review: ReviewState = "pending"


class ConceptFile(StrictModel):
    meta: ConceptMeta
    body: str
    sections: dict[str, str]

    @property
    def id(self) -> str:
        return self.meta.id


class Problem(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]{2,48}$")
    concept: str
    type: ProblemType
    difficulty: int = Field(ge=1, le=5)
    stem: str = Field(min_length=1)
    options: list[str] | None = None
    answer: str | int | bool | None = None
    answer_kind: AnswerKind | None = None
    answer_expr: str | None = None
    tolerance: Tolerance | None = None
    verify: ComputeSpec | None = None
    rubric: list[str] | None = None
    transfer: bool = False
    preview: bool = False
    sources: list[Source] = Field(default_factory=list)
    review: ReviewState = "pending"
    review_note: str | None = None

    @model_validator(mode="after")
    def fields_for_type(self) -> "Problem":
        if self.type == "compute":
            if not self.answer_kind or not self.answer_expr or self.answer is None or not self.verify:
                raise ValueError("compute problem requires answer_kind, answer_expr, answer and verify")
        elif self.type == "choice":
            if not self.options or len(self.options) < 2:
                raise ValueError("choice problem requires at least two options")
            if not isinstance(self.answer, int) or isinstance(self.answer, bool):
                raise ValueError("choice answer must be an integer index")
            if not 0 <= self.answer < len(self.options):
                raise ValueError("choice answer index out of range")
        elif self.type == "judge":
            if not isinstance(self.answer, bool):
                raise ValueError("judge answer must be boolean")
        elif self.type in {"proof", "freeform"}:
            if not self.rubric or len(self.rubric) < 3:
                raise ValueError("proof and freeform require at least three rubric items")
        return self


class EntryCheck(StrictModel):
    concept: str
    state: MasteryState


class Module(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]{2,32}$")
    title: str
    lectures: list[int] = Field(default_factory=list)
    concepts: list[str] = Field(min_length=1)
    entry_check: list[EntryCheck] = Field(default_factory=list)
    exit_criteria: list[str] = Field(min_length=1)


class Curriculum(StrictModel):
    course: str
    modules: list[Module] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_modules(self) -> "Curriculum":
        ids = [m.id for m in self.modules]
        if len(set(ids)) != len(ids):
            raise ValueError("module ids must be unique")
        return self


class Resource(StrictModel):
    id: str = Field(pattern=r"^[a-z0-9-]{2,32}$")
    type: Literal["mit_ocw", "web_book", "open_textbook", "video", "pdf", "other"]
    title: str
    url: str
    license: str = "see-source"
    retrieved_at: str | None = None


class Lecture(StrictModel):
    resource: str
    n: int = Field(ge=1)
    title: str
    notes_url: str | None = None
    video_id: str | None = None
    section: str | None = None
    title_zh: str | None = None
    summary: str | None = None
    problem: str | None = None
    solution: str | None = None
    transcript: str | None = None
    transcript_pdf: str | None = None


class SourceIndex(StrictModel):
    course: str
    resources: list[Resource] = Field(min_length=1)
    lectures: list[Lecture] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_resources(self) -> "SourceIndex":
        ids = [r.id for r in self.resources]
        if len(set(ids)) != len(ids):
            raise ValueError("resource ids must be unique")
        return self


class GlossaryTerm(StrictModel):
    term: str
    en: str | None = None
    aliases: list[str] = Field(default_factory=list)
    forbidden: list[str] = Field(default_factory=list)
    definition: str | None = Field(default=None, min_length=1, max_length=500)
    example: str | None = Field(default=None, min_length=1, max_length=500)
    introduced_at: str | None = None
    assumed: bool = False

    @model_validator(mode="after")
    def exactly_one_origin(self) -> "GlossaryTerm":
        if self.assumed and self.introduced_at is not None:
            raise ValueError("a term cannot be both assumed and introduced")
        return self


class Glossary(StrictModel):
    course: str
    terms: list[GlossaryTerm] = Field(default_factory=list)


class CoursePack(StrictModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    root: Path
    meta: CourseMeta
    curriculum: Curriculum
    source_index: SourceIndex
    concepts: dict[str, ConceptFile]
    problems: dict[str, Problem]
    glossary: Glossary | None = None

    @property
    def id(self) -> str:
        return self.meta.id


class ValidationIssue(StrictModel):
    code: str
    message: str
    path: str | None = None


class ValidationReport(StrictModel):
    course_id: str
    root: str
    strict: bool
    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues
