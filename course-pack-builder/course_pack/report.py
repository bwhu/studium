from __future__ import annotations

from collections import Counter
from pathlib import Path

from .loader import load_course
from .models import CoursePack


def build_report(pack: CoursePack) -> dict:
    problem_types = Counter(problem.type for problem in pack.problems.values())
    reviewed_concepts = sum(1 for concept in pack.concepts.values() if concept.meta.review == "approved")
    reviewed_problems = sum(1 for problem in pack.problems.values() if problem.review == "approved")
    sourced_problems = sum(1 for problem in pack.problems.values() if problem.sources)
    return {
        "course": pack.meta.id,
        "status": pack.meta.status,
        "modules": len(pack.curriculum.modules),
        "concepts": len(pack.concepts),
        "problems": len(pack.problems),
        "problem_types": dict(problem_types),
        "reviewed_concepts": reviewed_concepts,
        "reviewed_problems": reviewed_problems,
        "sourced_problems": sourced_problems,
        "resources": len(pack.source_index.resources),
        "lectures": len(pack.source_index.lectures),
    }


def report_course(root: Path) -> dict:
    pack, issues = load_course(root)
    if pack is None:
        return {"course": root.name, "issues": [issue.model_dump() for issue in issues]}
    result = build_report(pack)
    result["issues"] = [issue.model_dump() for issue in issues]
    return result
