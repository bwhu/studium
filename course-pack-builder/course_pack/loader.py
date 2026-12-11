from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import frontmatter
import yaml
from pydantic import ValidationError

from .models import (
    ConceptFile,
    ConceptMeta,
    CourseMeta,
    CoursePack,
    Curriculum,
    Glossary,
    GlossaryTerm,
    Problem,
    SourceIndex,
    ValidationIssue,
)


SECTION_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)


class CoursePackError(ValueError):
    pass


def read_yaml(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle)
    except FileNotFoundError as exc:
        raise CoursePackError(f"missing file: {path}") from exc
    except yaml.YAMLError as exc:
        raise CoursePackError(f"invalid yaml in {path}: {exc}") from exc


def parse_concept(path: Path) -> ConceptFile:
    text = path.read_text(encoding="utf-8")
    try:
        post = frontmatter.loads(text)
    except Exception as exc:
        raise CoursePackError(f"invalid front matter in {path}: {exc}") from exc
    meta = ConceptMeta.model_validate(post.metadata)
    body = post.content
    matches = list(SECTION_RE.finditer(body))
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        name = match.group(1).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        if name in sections:
            raise CoursePackError(f"duplicate section {name!r} in {path}")
        sections[name] = body[start:end].strip()
    return ConceptFile(meta=meta, body=body, sections=sections)


def load_course(root: Path) -> tuple[CoursePack | None, list[ValidationIssue]]:
    issues: list[ValidationIssue] = []
    required = ["course.yaml", "curriculum.yaml", "sources.yaml", "concepts", "problems"]
    for name in required:
        target = root / name
        if not target.exists():
            issues.append(ValidationIssue(code="V01", message=f"required path missing: {name}", path=str(target)))
    if issues:
        return None, issues

    try:
        meta = CourseMeta.model_validate(read_yaml(root / "course.yaml"))
    except (ValidationError, CoursePackError) as exc:
        issues.append(ValidationIssue(code="V02", message=f"course.yaml invalid: {exc}", path=str(root / "course.yaml")))
        return None, issues
    try:
        curriculum = Curriculum.model_validate(read_yaml(root / "curriculum.yaml"))
    except (ValidationError, CoursePackError) as exc:
        issues.append(
            ValidationIssue(code="V02", message=f"curriculum.yaml invalid: {exc}", path=str(root / "curriculum.yaml"))
        )
        return None, issues
    try:
        source_index = SourceIndex.model_validate(read_yaml(root / "sources.yaml"))
    except (ValidationError, CoursePackError) as exc:
        issues.append(ValidationIssue(code="V02", message=f"sources.yaml invalid: {exc}", path=str(root / "sources.yaml")))
        return None, issues

    if meta.id != root.name:
        issues.append(ValidationIssue(code="V03", message=f"course.id {meta.id!r} does not match directory {root.name!r}"))
    if curriculum.course != meta.id:
        issues.append(ValidationIssue(code="V03", message="curriculum.course does not match course.id"))
    if source_index.course != meta.id:
        issues.append(ValidationIssue(code="V03", message="sources.course does not match course.id"))

    concepts: dict[str, ConceptFile] = {}
    for path in sorted((root / "concepts").glob("*.md")):
        try:
            concept = parse_concept(path)
        except (ValidationError, CoursePackError) as exc:
            issues.append(ValidationIssue(code="V02", message=f"concept invalid: {exc}", path=str(path)))
            continue
        if concept.id in concepts:
            issues.append(ValidationIssue(code="V03", message=f"duplicate concept id: {concept.id}", path=str(path)))
            continue
        if concept.id != path.stem:
            issues.append(
                ValidationIssue(code="V03", message=f"concept id {concept.id!r} does not match file {path.name!r}", path=str(path))
            )
        concepts[concept.id] = concept

    problems: dict[str, Problem] = {}
    for path in sorted((root / "problems").glob("*.yaml")):
        raw = read_yaml(path)
        if raw is None:
            raw = []
        if not isinstance(raw, list):
            issues.append(ValidationIssue(code="V02", message="problem file must contain a list", path=str(path)))
            continue
        for item in raw:
            try:
                problem = Problem.model_validate(item)
            except ValidationError as exc:
                issues.append(ValidationIssue(code="V02", message=f"problem invalid in {path.name}: {exc}", path=str(path)))
                continue
            if problem.id in problems:
                issues.append(ValidationIssue(code="V03", message=f"duplicate problem id: {problem.id}", path=str(path)))
                continue
            problems[problem.id] = problem

    glossary = None
    glossary_path = root / "glossary.yaml"
    if glossary_path.exists():
        try:
            glossary = Glossary.model_validate(read_yaml(glossary_path))
        except (ValidationError, CoursePackError) as exc:
            issues.append(ValidationIssue(code="V02", message=f"glossary invalid: {exc}", path=str(glossary_path)))
    if glossary and glossary.course != meta.id:
        issues.append(ValidationIssue(code="V03", message="glossary.course does not match course.id"))

    pack = CoursePack(
        root=root,
        meta=meta,
        curriculum=curriculum,
        source_index=source_index,
        concepts=concepts,
        problems=problems,
        glossary=glossary,
    )
    issues.extend(structural_issues(pack))
    return pack, issues


def structural_issues(pack: CoursePack) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    module_concepts: list[str] = []
    seen_in_order: set[str] = set()
    modules = {module.id: module for module in pack.curriculum.modules}

    for concept in pack.concepts.values():
        if concept.meta.module not in modules:
            issues.append(
                ValidationIssue(code="V05", message=f"concept {concept.id} references unknown module {concept.meta.module}")
            )

    for module in pack.curriculum.modules:
        for concept_id in module.concepts:
            if concept_id not in pack.concepts:
                issues.append(
                    ValidationIssue(code="V05", message=f"module {module.id} references unknown concept {concept_id}")
                )
                continue
            if concept_id in seen_in_order:
                issues.append(ValidationIssue(code="V05", message=f"concept {concept_id} appears more than once in curriculum"))
            seen_in_order.add(concept_id)
            module_concepts.append(concept_id)
        for check in module.entry_check:
            if check.concept not in pack.concepts:
                issues.append(
                    ValidationIssue(
                        code="V10",
                        message=f"module {module.id} entry_check references unknown concept {check.concept}",
                    )
                )
        if not module.exit_criteria:
            issues.append(ValidationIssue(code="V10", message=f"module {module.id} has no exit criteria"))

    for concept_id, concept in pack.concepts.items():
        if concept_id not in seen_in_order:
            issues.append(ValidationIssue(code="V05", message=f"concept {concept_id} is not placed in any module"))
        for prereq in concept.meta.prereq:
            if prereq not in pack.concepts:
                issues.append(ValidationIssue(code="V04", message=f"concept {concept_id} has unknown prereq {prereq}"))
                continue
            try:
                prereq_position = module_concepts.index(prereq)
                concept_position = module_concepts.index(concept_id)
            except ValueError:
                continue
            if prereq_position >= concept_position:
                issues.append(
                    ValidationIssue(
                        code="V05",
                        message=f"prereq {prereq} is not taught before concept {concept_id}",
                    )
                )

    issues.extend(_cycle_issues(pack))
    issues.extend(_section_issues(pack))
    issues.extend(_source_issues(pack))
    issues.extend(_problem_issues(pack))
    issues.extend(_glossary_issues(pack))
    return issues


def _mentions(body: str, item: GlossaryTerm, names: list[str]) -> bool:
    own = [item.term, *item.aliases]
    masked = body
    for name in names:
        if name in own:
            continue
        if len(name) > len(item.term) and any(mine in name for mine in own):
            masked = masked.replace(name, "〇")
    return any(name in masked for name in own)


def _glossary_issues(pack: CoursePack) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    glossary = pack.glossary
    if glossary is None:
        return issues
    order = module_order(pack)
    position = {concept: index for index, concept in enumerate(order)}
    names = [name for item in glossary.terms for name in [item.term, *item.aliases]]
    for item in glossary.terms:
        if item.introduced_at is None:
            if not item.assumed:
                issues.append(
                    ValidationIssue(
                        code="V12", message=f"glossary term {item.term!r} is neither introduced_at nor assumed"
                    )
                )
            continue
        if item.introduced_at not in pack.concepts:
            issues.append(
                ValidationIssue(
                    code="V12",
                    message=f"glossary term {item.term!r} introduces at unknown concept {item.introduced_at}",
                )
            )
            continue
        if item.introduced_at not in position:
            continue
        if not item.example:
            issues.append(
                ValidationIssue(
                    code="V14",
                    message=f"glossary term {item.term!r} is introduced but has no worked example",
                )
            )
        intro = pack.concepts[item.introduced_at]
        first_section = next(iter(intro.sections.values()), intro.body)
        if not _mentions(first_section, item, names):
            issues.append(
                ValidationIssue(
                    code="V13",
                    message=f"concept {item.introduced_at} introduces {item.term!r} but its first section never defines it",
                )
            )
        for earlier in order[: position[item.introduced_at]]:
            if _mentions(pack.concepts[earlier].body, item, names):
                issues.append(
                    ValidationIssue(
                        code="V11",
                        message=f"concept {earlier} uses {item.term!r} before {item.introduced_at} introduces it",
                    )
                )
    return issues


def _cycle_issues(pack: CoursePack) -> list[ValidationIssue]:
    graph = {cid: [p for p in concept.meta.prereq if p in pack.concepts] for cid, concept in pack.concepts.items()}
    state: dict[str, int] = {}

    def visit(node: str, stack: list[str]) -> None:
        if state.get(node) == 1:
            cycle = " -> ".join(stack + [node])
            raise CoursePackError(f"prereq cycle: {cycle}")
        if state.get(node) == 2:
            return
        state[node] = 1
        for nxt in graph.get(node, []):
            visit(nxt, stack + [node])
        state[node] = 2

    issues: list[ValidationIssue] = []
    try:
        for node in graph:
            visit(node, [])
    except CoursePackError as exc:
        issues.append(ValidationIssue(code="V04", message=str(exc)))
    return issues


def _section_issues(pack: CoursePack) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    expected = pack.meta.concept_sections
    for concept in pack.concepts.values():
        actual = list(concept.sections)
        if actual != expected:
            issues.append(
                ValidationIssue(
                    code="V06",
                    message=f"concept {concept.id} sections {actual} do not match {expected}",
                )
            )
        for name, content in concept.sections.items():
            if not content:
                issues.append(ValidationIssue(code="V06", message=f"concept {concept.id} section {name} is empty"))
    return issues


def _source_issues(pack: CoursePack) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    resources = {resource.id: resource for resource in pack.source_index.resources}
    lectures = {(lecture.resource, lecture.n) for lecture in pack.source_index.lectures}
    for concept in pack.concepts.values():
        if pack.meta.sources_required and not concept.meta.sources:
            issues.append(ValidationIssue(code="V07", message=f"concept {concept.id} has no sources"))
        for source in concept.meta.sources:
            if source.resource not in resources:
                issues.append(
                    ValidationIssue(
                        code="V07",
                        message=f"concept {concept.id} references unknown resource {source.resource}",
                    )
                )
            if source.lecture is not None and (source.resource, source.lecture) not in lectures:
                issues.append(
                    ValidationIssue(
                        code="V07",
                        message=f"concept {concept.id} references missing lecture {source.resource}#{source.lecture}",
                    )
                )
    return issues


def _problem_issues(pack: CoursePack) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    order = module_order(pack)
    position = {concept: index for index, concept in enumerate(order)}
    terms = list(pack.glossary.terms) if pack.glossary else []
    names = [name for item in terms for name in [item.term, *item.aliases]]
    symbols = (("^T", "转置"), ("^{-1}", "逆矩阵"), ("\\det", "行列式"))
    for problem in pack.problems.values():
        if problem.concept not in pack.concepts:
            issues.append(ValidationIssue(code="V08", message=f"problem {problem.id} references unknown concept"))
        if problem.type not in pack.meta.problem_types:
            issues.append(ValidationIssue(code="V08", message=f"problem {problem.id} type {problem.type} not declared"))
        if problem.type == "compute" and (not problem.answer_kind or not problem.verify):
            issues.append(ValidationIssue(code="V09", message=f"problem {problem.id} compute fields incomplete"))
        if problem.type in {"proof", "freeform"} and (not problem.rubric or len(problem.rubric) < 3):
            issues.append(ValidationIssue(code="V09", message=f"problem {problem.id} has fewer than three rubric items"))
        if problem.preview or problem.concept not in position:
            continue
        owner = position[problem.concept]
        hits: list[str] = []
        for item in terms:
            if item.introduced_at is None or item.introduced_at not in position:
                continue
            if position[item.introduced_at] <= owner:
                continue
            if _mentions(problem.stem, item, names):
                hits.append(item.term)
        for marker, term in symbols:
            if marker not in problem.stem or term in hits:
                continue
            target = next((item for item in terms if item.term == term), None)
            if target is None or target.introduced_at is None or target.introduced_at not in position:
                continue
            if position[target.introduced_at] <= owner:
                continue
            hits.append(term)
        for term in hits:
            issues.append(
                ValidationIssue(
                    code="V15",
                    message=f"problem {problem.id} stem uses {term!r} before this concept reaches it",
                )
            )
    return issues


def module_order(pack: CoursePack) -> list[str]:
    return [concept for module in pack.curriculum.modules for concept in module.concepts]
