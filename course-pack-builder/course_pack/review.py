from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml

from .compute import ComputeError, check_problem
from .loader import load_course


REQUIRED_SECTIONS = ("definition", "intuition", "example", "counterexample", "misconception")


def _concept_checks(concept) -> list[str]:
    checks = []
    missing = [name for name in REQUIRED_SECTIONS if not concept.sections.get(name, "").strip()]
    if missing:
        checks.append("缺少段落: " + ", ".join(missing))
    else:
        checks.append("五段齐全")
    if concept.meta.sources:
        checks.append(f"来源 {len(concept.meta.sources)} 条")
    else:
        checks.append("缺少来源")
    return checks


def _problem_checks(problem) -> list[str]:
    checks = []
    if problem.sources:
        checks.append(f"来源 {len(problem.sources)} 条")
    elif problem.review_note:
        checks.append("新编内容，有 review_note")
    else:
        checks.append("缺少来源与 review_note")
    if problem.type == "compute":
        try:
            result = check_problem(problem)
        except ComputeError as exc:
            checks.append(f"判分表达式有误: {exc}")
        else:
            checks.append("判分自洽" if result.equal else f"判分不自洽: {result.detail}")
    if problem.type in {"proof", "freeform"}:
        checks.append(f"评分要点 {len(problem.rubric or [])} 条")
    if problem.transfer:
        checks.append("迁移题")
    return checks


def build_review(root: Path) -> dict:
    pack, issues = load_course(root)
    if pack is None:
        raise RuntimeError("course pack failed to load: " + "; ".join(issue.message for issue in issues))
    concepts = []
    for concept_id, concept in pack.concepts.items():
        concepts.append(
            {
                "id": concept_id,
                "name": concept.meta.name,
                "module": concept.meta.module,
                "file": f"concepts/{concept_id}.md",
                "checks": _concept_checks(concept),
                "status": concept.meta.review,
            }
        )
    problems = []
    for problem_id, problem in pack.problems.items():
        problems.append(
            {
                "id": problem_id,
                "concept": problem.concept,
                "type": problem.type,
                "difficulty": problem.difficulty,
                "stem": problem.stem,
                "checks": _problem_checks(problem),
                "status": problem.review,
            }
        )
    by_concept: dict[str, int] = {}
    for problem in pack.problems.values():
        by_concept[problem.concept] = by_concept.get(problem.concept, 0) + 1
    summary = {
        "concepts": len(concepts),
        "problems": len(problems),
        "min_problems_per_concept": pack.meta.min_problems_per_concept,
        "concepts_below_minimum": sorted(
            concept_id
            for concept_id in pack.concepts
            if by_concept.get(concept_id, 0) < pack.meta.min_problems_per_concept
        ),
        "pending": len(concepts) + len(problems),
    }
    return {
        "course": pack.meta.id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "concepts": concepts,
        "problems": problems,
    }


def write_review(root: Path) -> Path:
    payload = build_review(root)
    output = root / "review.yaml"
    output.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return output


def approve_all(root: Path, by: str, note: str) -> dict:
    approved = {"concepts": 0, "problems": 0}
    for path in sorted((root / "concepts").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if "review: pending" not in text:
            continue
        path.write_text(text.replace("review: pending", "review: approved", 1), encoding="utf-8")
        approved["concepts"] += 1
    for path in sorted((root / "problems").glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        count = text.count("review: pending")
        if not count:
            continue
        path.write_text(text.replace("review: pending", "review: approved"), encoding="utf-8")
        approved["problems"] += count
    payload = build_review(root)
    for item in payload["concepts"]:
        item["status"] = "approved"
        item["approved_by"] = by
    for item in payload["problems"]:
        item["status"] = "approved"
        item["approved_by"] = by
    payload["summary"]["pending"] = 0
    payload["approval"] = {
        "by": by,
        "at": datetime.now(timezone.utc).isoformat(),
        "note": note,
        "approved": approved,
    }
    output = root / "review.yaml"
    output.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return approved
