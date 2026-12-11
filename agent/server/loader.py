from __future__ import annotations

import re
from pathlib import Path

import frontmatter
import yaml

from .models import (
    CourseIndex,
    CourseMeta,
    Concept,
    EntryCheck,
    GlossaryTerm,
    Lecture,
    Module,
    Problem,
    SourceRef,
)


SECTION_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)
VALID_PROBLEM_TYPES = {"compute", "choice", "judge", "proof", "freeform"}
VALID_STATES = {"untouched", "heard", "solve", "prove", "transfer"}
SYMBOL_TERMS = (
    ("^T", "转置"),
    ("^{-1}", "逆矩阵"),
    ("\\det", "行列式"),
)


class CourseLoadError(RuntimeError):
    def __init__(self, issues: list[str]):
        self.issues = issues
        super().__init__("\n".join(issues))


def _yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a mapping")
    return data


def _sources(items: list[dict] | None) -> tuple[SourceRef, ...]:
    result = []
    for item in items or []:
        result.append(
            SourceRef(
                kind=str(item["kind"]),
                resource=str(item["resource"]),
                lecture=item.get("lecture"),
                page=item.get("page"),
                chapter=item.get("chapter"),
                start=item.get("start"),
                url=item.get("url"),
            )
        )
    return tuple(result)


def _sections(body: str) -> dict[str, str]:
    matches = list(SECTION_RE.finditer(body))
    result: dict[str, str] = {}
    for index, match in enumerate(matches):
        name = match.group(1).strip()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        if name in result:
            raise ValueError(f"duplicate section {name}")
        result[name] = body[match.end() : end].strip()
    return result


def _concept(path: Path) -> Concept:
    post = frontmatter.loads(path.read_text(encoding="utf-8"))
    meta = post.metadata
    return Concept(
        id=str(meta["id"]),
        name=str(meta["name"]),
        name_en=meta.get("name_en"),
        module=str(meta["module"]),
        prereq=tuple(meta.get("prereq") or []),
        sources=_sources(meta.get("sources")),
        difficulty=int(meta.get("difficulty", 3)),
        sections=_sections(post.content),
        review=str(meta.get("review", "pending")),
    )


def _problem(item: dict) -> Problem:
    verify = item.get("verify") or {}
    tolerance = item.get("tolerance")
    if tolerance:
        tolerance = {key: float(value) for key, value in tolerance.items() if value is not None}
    return Problem(
        id=str(item["id"]),
        concept_id=str(item["concept"]),
        type=item["type"],
        difficulty=int(item.get("difficulty", 3)),
        stem=str(item["stem"]),
        options=tuple(item.get("options") or []),
        answer=item.get("answer"),
        answer_kind=item.get("answer_kind"),
        answer_expr=item.get("answer_expr"),
        tolerance=tolerance,
        verify_expr=verify.get("expr"),
        verify_expect=verify.get("expect"),
        rubric=tuple(item.get("rubric") or []),
        transfer=bool(item.get("transfer", False)),
        preview=bool(item.get("preview", False)),
        sources=_sources(item.get("sources")),
        review=str(item.get("review", "pending")),
        review_note=item.get("review_note"),
    )


def _first_section(text: str) -> str:
    match = re.search(r"^##[ \t]+.+?[ \t]*\n(.*?)(?=^##[ \t]+|\Z)", text, re.S | re.M)
    return match.group(1) if match else text


def _cycle(edges: dict[str, tuple[str, ...]]) -> list[str] | None:
    state: dict[str, int] = {}

    def visit(node: str, stack: list[str]) -> list[str] | None:
        if state.get(node) == 1:
            return stack + [node]
        if state.get(node) == 2:
            return None
        state[node] = 1
        for nxt in edges.get(node, ()):
            cycle = visit(nxt, stack + [node])
            if cycle:
                return cycle
        state[node] = 2
        return None

    for node in edges:
        cycle = visit(node, [])
        if cycle:
            return cycle
    return None


def mentions_term(text: str, item: GlossaryTerm, glossary: list[GlossaryTerm]) -> bool:
    own = item.names()
    masked = text
    for other in glossary:
        if other is item:
            continue
        for name in other.names():
            if len(name) > len(item.term) and any(mine in name for mine in own):
                masked = masked.replace(name, "〇")
    return any(name in masked for name in own)


def load_course(root: Path) -> CourseIndex:
    root = root.resolve()
    issues: list[str] = []
    for name in ("course.yaml", "curriculum.yaml", "sources.yaml", "concepts", "problems"):
        if not (root / name).exists():
            issues.append(f"V01 {root.name}: missing {name}")
    if issues:
        raise CourseLoadError(issues)

    meta_raw = _yaml(root / "course.yaml")
    if meta_raw.get("schema_version") != 1:
        issues.append(f"V02 {root.name}: unsupported schema_version {meta_raw.get('schema_version')!r}")
    if meta_raw.get("id") != root.name:
        issues.append(f"V03 {root.name}: course.id does not match directory")
    problem_types = tuple(meta_raw.get("problem_types") or [])
    if not set(problem_types) <= VALID_PROBLEM_TYPES:
        issues.append(f"V08 {root.name}: unknown problem type in {problem_types}")
    meta = CourseMeta(
        schema_version=int(meta_raw.get("schema_version", 0)),
        id=str(meta_raw.get("id", "")),
        title=str(meta_raw.get("title", "")),
        domain=str(meta_raw.get("domain", "other")),
        status=str(meta_raw.get("status", "draft")),
        problem_types=problem_types,
        verifiers=tuple(meta_raw.get("verifiers") or []),
        sources_required=bool(meta_raw.get("sources_required", True)),
        license=str(meta_raw.get("license", "see-source")),
        language=str(meta_raw.get("language", "zh")),
        title_en=meta_raw.get("title_en"),
        source_course=meta_raw.get("source_course"),
        min_problems_per_concept=int(meta_raw.get("min_problems_per_concept", 6)),
        strict_exempt=tuple(meta_raw.get("strict_exempt") or []),
    )
    sections_expected = [str(item) for item in meta_raw.get("concept_sections") or []]

    curriculum = _yaml(root / "curriculum.yaml")
    modules: list[Module] = []
    for raw_module in curriculum.get("modules") or []:
        checks = tuple(
            EntryCheck(concept_id=str(item["concept"]), required_state=item["state"])
            for item in raw_module.get("entry_check") or []
        )
        for check in checks:
            if check.required_state not in VALID_STATES:
                issues.append(f"V10 {root.name}: invalid entry state {check.required_state}")
        modules.append(
            Module(
                id=str(raw_module["id"]),
                title=str(raw_module["title"]),
                concepts=tuple(raw_module.get("concepts") or []),
                entry_check=checks,
                exit_criteria=tuple(raw_module.get("exit_criteria") or []),
            )
        )

    concepts: dict[str, Concept] = {}
    for path in sorted((root / "concepts").glob("*.md")):
        try:
            concept = _concept(path)
        except Exception as exc:
            issues.append(f"V02 {path.name}: {exc}")
            continue
        if concept.id in concepts:
            issues.append(f"V03 {root.name}: duplicate concept {concept.id}")
            continue
        if concept.id != path.stem:
            issues.append(f"V03 {path.name}: id {concept.id} does not match filename")
        concepts[concept.id] = concept
        if list(concept.sections) != sections_expected:
            issues.append(f"V06 {concept.id}: sections {list(concept.sections)} do not match {sections_expected}")
        if meta.sources_required and not concept.sources:
            issues.append(f"V07 {concept.id}: missing sources")

    glossary: list[GlossaryTerm] = []
    glossary_path = root / "glossary.yaml"
    if glossary_path.exists():
        raw = _yaml(glossary_path)
        if not isinstance(raw.get("terms"), list):
            issues.append(f"V12 {glossary_path.name}: terms must be a list")
        else:
            if raw.get("course") != meta.id:
                issues.append(f"V03 {glossary_path.name}: course does not match {meta.id}")
            seen_terms: set[str] = set()
            for item in raw["terms"]:
                item = item or {}
                term = str(item.get("term") or "").strip()
                definition = str(item.get("definition") or "").strip()
                if not term or not definition:
                    issues.append(f"V12 {glossary_path.name}: term and definition are both required")
                    continue
                if term in seen_terms:
                    issues.append(f"V03 {glossary_path.name}: duplicate term {term}")
                    continue
                seen_terms.add(term)
                assumed = bool(item.get("assumed", False))
                aliases = tuple(str(alias).strip() for alias in item.get("aliases") or [] if str(alias).strip())
                example = str(item.get("example") or "").strip() or None
                introduced_at = item.get("introduced_at")
                introduced_at = str(introduced_at) if introduced_at is not None else None
                if introduced_at is None and not assumed:
                    issues.append(f"V12 {term}: neither introduced_at nor assumed")
                if introduced_at is not None and assumed:
                    issues.append(f"V12 {term}: cannot be both introduced and assumed")
                if introduced_at is not None and example is None:
                    issues.append(f"V14 {term}: introduced terms need a worked example")
                if introduced_at is not None and introduced_at not in concepts:
                    issues.append(f"V12 {term}: unknown concept {introduced_at}")
                    introduced_at = None
                glossary.append(
                    GlossaryTerm(
                        term=term,
                        definition=definition,
                        introduced_at=introduced_at,
                        assumed=assumed,
                        aliases=aliases,
                        example=example,
                    )
                )

    problems: dict[str, Problem] = {}
    for path in sorted((root / "problems").glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or []
        if not isinstance(raw, list):
            issues.append(f"V02 {path.name}: problem file must be a list")
            continue
        for item in raw:
            try:
                problem = _problem(item)
            except Exception as exc:
                issues.append(f"V02 {path.name}: {exc}")
                continue
            if problem.id in problems:
                issues.append(f"V03 {root.name}: duplicate problem {problem.id}")
                continue
            problems[problem.id] = problem
            if problem.concept_id not in concepts:
                issues.append(f"V08 {problem.id}: unknown concept {problem.concept_id}")
            if problem.type not in problem_types:
                issues.append(f"V08 {problem.id}: type {problem.type} not declared")
            if problem.type == "compute" and not (
                problem.answer_kind and problem.answer_expr is not None and problem.verify_expr
            ):
                issues.append(f"V09 {problem.id}: incomplete compute problem")
            if problem.type in {"proof", "freeform"} and len(problem.rubric) < 3:
                issues.append(f"V09 {problem.id}: fewer than three rubric items")

    order = [concept_id for module in modules for concept_id in module.concepts]
    for module in modules:
        for concept_id in module.concepts:
            if concept_id not in concepts:
                issues.append(f"V05 {module.id}: unknown concept {concept_id}")
        for check in module.entry_check:
            if check.concept_id not in concepts:
                issues.append(f"V10 {module.id}: unknown entry check concept {check.concept_id}")
        if not module.exit_criteria:
            issues.append(f"V10 {module.id}: no exit criteria")
    for concept_id in concepts:
        if concept_id not in order:
            issues.append(f"V05 {concept_id}: not placed in curriculum")
    for concept in concepts.values():
        if concept.module not in {module.id for module in modules}:
            issues.append(f"V05 {concept.id}: unknown module {concept.module}")
        for prereq in concept.prereq:
            if prereq not in concepts:
                issues.append(f"V04 {concept.id}: unknown prereq {prereq}")
                continue
            if prereq in order and concept.id in order and order.index(prereq) >= order.index(concept.id):
                issues.append(f"V05 {concept.id}: prereq {prereq} is not taught earlier")

    edges = {concept_id: tuple(concept.prereq) for concept_id, concept in concepts.items()}
    cycle = _cycle(edges)
    if cycle:
        issues.append(f"V04 prerequisite cycle: {' -> '.join(cycle)}")

    for item in glossary:
        if item.introduced_at is None:
            continue
        position = order.index(item.introduced_at)
        intro = concepts[item.introduced_at]
        if not mentions_term(_first_section(intro.section_text(100000)[0]), item, glossary):
            issues.append(f"V13 {item.introduced_at}: first section never defines {item.term}")
        for earlier in order[:position]:
            body = concepts[earlier].section_text(100000)[0]
            if mentions_term(body, item, glossary):
                issues.append(f"V11 {earlier}: uses {item.term} before {item.introduced_at} introduces it")

    problem_blockers: dict[str, tuple[str, ...]] = {}
    for problem in problems.values():
        if problem.preview or problem.concept_id not in order:
            continue
        owner = order.index(problem.concept_id)
        hits: list[str] = []
        for item in glossary:
            if item.introduced_at is None or item.introduced_at not in order:
                continue
            if order.index(item.introduced_at) <= owner:
                continue
            if mentions_term(problem.stem, item, glossary):
                hits.append(item.term)
        for marker, term in SYMBOL_TERMS:
            if marker not in problem.stem or term in hits:
                continue
            target = next((item for item in glossary if item.term == term), None)
            if target is None or target.introduced_at is None or target.introduced_at not in order:
                continue
            if order.index(target.introduced_at) <= owner:
                continue
            hits.append(term)
        if hits:
            problem_blockers[problem.id] = tuple(hits)

    resources = {
        str(item["id"]): item for item in (_yaml(root / "sources.yaml").get("resources") or [])
    }
    lecture_rows = _yaml(root / "sources.yaml").get("lectures") or []
    lectures = {(str(item["resource"]), int(item["n"])) for item in lecture_rows}
    lecture_index: dict[tuple[str, int], Lecture] = {}
    for item in lecture_rows:
        key = (str(item["resource"]), int(item["n"]))
        if key in lecture_index:
            issues.append(f"V03 {root.name}: duplicate lecture {key[0]}#{key[1]}")
            continue
        lecture_index[key] = Lecture(
            n=int(item["n"]),
            resource=str(item["resource"]),
            section=item.get("section"),
            title=str(item["title"]),
            title_zh=item.get("title_zh"),
            summary=item.get("summary"),
            problem=item.get("problem"),
            solution=item.get("solution"),
            transcript=item.get("transcript"),
            video_id=item.get("video_id"),
            transcript_pdf=item.get("transcript_pdf"),
        )
    for concept in concepts.values():
        for source in concept.sources:
            if source.resource not in resources:
                issues.append(f"V07 {concept.id}: unknown resource {source.resource}")
            if source.lecture is not None and (source.resource, source.lecture) not in lectures:
                issues.append(f"V07 {concept.id}: missing lecture {source.resource}#{source.lecture}")

    if issues:
        raise CourseLoadError(issues)

    corpus = tuple((concept.id, f"{concept.name} {concept.name_en or ''} {concept.section_text(100000)[0]}") for concept in concepts.values())
    return CourseIndex(
        root=root,
        meta=meta,
        modules=tuple(modules),
        concepts=concepts,
        problems=problems,
        prereq_edges=edges,
        search_corpus=corpus,
        lectures=lecture_index,
        glossary=tuple(glossary),
        problem_blockers=problem_blockers,
    )


def load_courses(root: Path) -> dict[str, CourseIndex]:
    if not root.exists():
        raise CourseLoadError([f"courses directory does not exist: {root}"])
    indexes: dict[str, CourseIndex] = {}
    all_issues: list[str] = []
    for path in sorted(item for item in root.iterdir() if item.is_dir()):
        try:
            index = load_course(path)
        except CourseLoadError as exc:
            all_issues.extend(exc.issues)
            continue
        indexes[index.meta.id] = index
    if all_issues:
        raise CourseLoadError(all_issues)
    if not indexes:
        raise CourseLoadError([f"no course packs found in {root}"])
    return indexes
