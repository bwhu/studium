from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .loader import CourseLoadError, load_course
from .tools.grading import ComputeError, compare_values


def strict_issues(index) -> list[str]:
    issues: list[str] = []
    by_concept: dict[str, list] = {concept_id: [] for concept_id in index.concepts}
    for problem in index.problems.values():
        if problem.concept_id in by_concept:
            by_concept[problem.concept_id].append(problem)

    for concept_id, concept in index.concepts.items():
        problems = by_concept[concept_id]
        if len(problems) < index.meta.min_problems_per_concept:
            issues.append(
                f"P01 {concept_id}: {len(problems)} problems, minimum is {index.meta.min_problems_per_concept}"
            )
        if len([item for item in problems if item.type in {"compute", "judge"}]) < 3:
            issues.append(f"P01 {concept_id}: fewer than three compute/judge problems")
        if concept_id not in index.meta.strict_exempt:
            if not any(item.type in {"proof", "freeform"} for item in problems):
                issues.append(f"P02 {concept_id}: no proof or freeform problem")
            if not any(item.transfer for item in problems):
                issues.append(f"P02 {concept_id}: no transfer problem")
        if concept.review != "approved":
            issues.append(f"P04 {concept_id}: concept is not approved")

    for problem in index.problems.values():
        if problem.type == "compute":
            try:
                first = compare_values(
                    problem.verify_expr or "",
                    problem.verify_expect or "",
                    problem.answer_kind or "scalar",
                    problem.tolerance,
                )
                second = compare_values(
                    problem.answer_expr or "",
                    problem.verify_expect or "",
                    problem.answer_kind or "scalar",
                    problem.tolerance,
                )
            except ComputeError as exc:
                issues.append(f"P03 {problem.id}: {exc}")
            else:
                if not first.equal:
                    issues.append(f"P03 {problem.id}: verify.expr does not match expect")
                if not second.equal:
                    issues.append(f"P03 {problem.id}: answer_expr does not match expect")
        if problem.review != "approved":
            issues.append(f"P04 {problem.id}: problem is not approved")
        if not problem.sources and not problem.review_note:
            issues.append(f"P05 {problem.id}: no sources or review_note")

    for problem_id, terms in sorted(index.problem_blockers.items()):
        issues.append(
            f"P06 {problem_id}: stem uses {', '.join(terms)} before this concept reaches it; "
            "rewrite the stem or move the problem to the later concept"
        )
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="server.validate")
    parser.add_argument("path", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(argv)
    try:
        index = load_course(args.path)
    except CourseLoadError as exc:
        print("FAIL")
        for issue in exc.issues:
            print(issue)
        return 1
    issues = strict_issues(index) if args.strict else []
    print(f"course: {index.meta.id}")
    print(f"concepts: {len(index.concepts)}  problems: {len(index.problems)}")
    if issues:
        print(f"FAIL ({len(issues)} issues)")
        for issue in issues:
            print(issue)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
