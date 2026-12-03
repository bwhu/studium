from __future__ import annotations

from pathlib import Path

from .compute import ComputeError, check_problem
from .loader import load_course
from .models import CoursePack, ValidationIssue, ValidationReport


def validate_course(root: Path, strict: bool = False) -> ValidationReport:
    root = root.resolve()
    pack, issues = load_course(root)
    course_id = pack.meta.id if pack else root.name
    if pack and strict:
        issues.extend(strict_issues(pack))
    return ValidationReport(course_id=course_id, root=str(root), strict=strict, issues=issues)


def strict_issues(pack: CoursePack) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    by_concept: dict[str, list] = {concept_id: [] for concept_id in pack.concepts}
    for problem in pack.problems.values():
        if problem.concept in by_concept:
            by_concept[problem.concept].append(problem)

    for concept_id, concept in pack.concepts.items():
        problems = by_concept[concept_id]
        if len(problems) < pack.meta.min_problems_per_concept:
            issues.append(
                ValidationIssue(
                    code="P01",
                    message=f"concept {concept_id} has {len(problems)} problems, minimum is {pack.meta.min_problems_per_concept}",
                )
            )
        objective = [problem for problem in problems if problem.type in {"compute", "judge"}]
        if len(objective) < 3:
            issues.append(ValidationIssue(code="P01", message=f"concept {concept_id} has fewer than three compute/judge problems"))

        if concept_id not in pack.meta.strict_exempt:
            if not any(problem.type in {"proof", "freeform"} for problem in problems):
                issues.append(ValidationIssue(code="P02", message=f"concept {concept_id} has no proof or freeform problem"))
            if not any(problem.transfer for problem in problems):
                issues.append(ValidationIssue(code="P02", message=f"concept {concept_id} has no transfer problem"))

        if concept.meta.review != "approved":
            issues.append(ValidationIssue(code="P04", message=f"concept {concept_id} is not approved"))
        if pack.meta.sources_required and not concept.meta.sources:
            issues.append(ValidationIssue(code="P05", message=f"concept {concept_id} has no source"))

    for problem in pack.problems.values():
        if problem.type == "compute":
            try:
                result = check_problem(problem)
            except (ComputeError, Exception) as exc:
                issues.append(ValidationIssue(code="P03", message=f"problem {problem.id} compute check failed: {exc}"))
            else:
                if not result.equal:
                    issues.append(ValidationIssue(code="P03", message=f"problem {problem.id}: {result.detail}"))
        if problem.review != "approved":
            issues.append(ValidationIssue(code="P04", message=f"problem {problem.id} is not approved"))
        if not problem.sources and not problem.review_note:
            issues.append(
                ValidationIssue(
                    code="P05",
                    message=f"problem {problem.id} has neither sources nor a review_note for new content",
                )
            )
    return issues


def format_report(report: ValidationReport) -> str:
    lines = [f"course: {report.course_id}", f"root: {report.root}", f"strict: {report.strict}"]
    if report.ok:
        lines.append("result: OK")
        return "\n".join(lines)
    lines.append(f"result: FAIL ({len(report.issues)} issues)")
    for issue in report.issues:
        path = f" [{issue.path}]" if issue.path else ""
        lines.append(f"{issue.code}: {issue.message}{path}")
    return "\n".join(lines)
