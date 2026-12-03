from __future__ import annotations

from pathlib import Path

import yaml

from .models import CourseMeta, Curriculum, Module, Resource, SourceIndex


CONCEPT_TEMPLATE = """---
id: {concept_id}
name: {name}
name_en: {name_en}
module: {module}
prereq: {prereq}
sources: {sources}
difficulty: {difficulty}
review: pending
---

## definition

TODO: 写入定义，并标注来源讲次或页码。

## intuition

TODO: 写入几何直觉或直观解释。

## example

TODO: 写入一个完整算例。

## counterexample

TODO: 写入一个不满足条件的反例。

## misconception

TODO: 写入常见误解及纠正。
"""


def write_yaml(path: Path, data: dict) -> None:
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def default_sources(lecture: int) -> list[dict]:
    return [
        {"kind": "notes", "resource": "ocw1806", "lecture": lecture, "page": 1},
        {"kind": "video", "resource": "ocw1806", "lecture": lecture, "start": "00:00"},
    ]


def _flow(value: list) -> str:
    return "[" + ", ".join(str(item) for item in value) + "]"


def scaffold_course(
    output: Path,
    course_id: str,
    title: str,
    concepts: list[tuple[str, str]],
    sources: list[tuple[str, str, str]],
    domain: str = "math",
    language: str = "zh",
    license_name: str = "CC-BY-NC-SA-4.0",
    source_course: str | None = None,
) -> Path:
    if not concepts:
        raise ValueError("at least one concept is required")
    output.mkdir(parents=True, exist_ok=True)
    (output / "concepts").mkdir(exist_ok=True)
    (output / "problems").mkdir(exist_ok=True)
    (output / "assets").mkdir(exist_ok=True)

    meta = CourseMeta(
        schema_version=1,
        id=course_id,
        title=title,
        domain=domain,
        language=language,
        status="draft",
        concept_sections=["definition", "intuition", "example", "counterexample", "misconception"],
        problem_types=["compute", "choice", "judge", "proof", "freeform"],
        verifiers=["sympy"] if domain == "math" else [],
        sources_required=True,
        min_problems_per_concept=6,
        license=license_name,
        source_course=source_course,
    )
    write_yaml(output / "course.yaml", meta.model_dump(exclude_none=True))

    module = Module(
        id="m1",
        title="模块一",
        concepts=[concept_id for concept_id, _ in concepts],
        entry_check=[],
        exit_criteria=["TODO: 写入可判定的模块完成标准"],
    )
    curriculum = Curriculum(course=course_id, modules=[module])
    write_yaml(output / "curriculum.yaml", curriculum.model_dump())

    resources = [
        Resource(id=resource_id, type="other", title=resource_id, url=url, license=resource_license)
        for resource_id, url, resource_license in sources
    ]
    if not resources:
        raise ValueError("at least one source is required")
    source_index = SourceIndex(course=course_id, resources=resources, lectures=[])
    write_yaml(output / "sources.yaml", source_index.model_dump())

    for concept_id, name in concepts:
        path = output / "concepts" / f"{concept_id}.md"
        path.write_text(
            CONCEPT_TEMPLATE.format(
                concept_id=concept_id,
                name=name,
                name_en="",
                module="m1",
                prereq="[]",
                sources="[]",
                difficulty=3,
            ),
            encoding="utf-8",
        )
        write_yaml(output / "problems" / f"{concept_id}.yaml", [])

    write_yaml(output / "glossary.yaml", {"course": course_id, "terms": []})
    write_yaml(output / "review.yaml", {"concepts": [], "problems": []})
    return output


def scaffold_from_plan(plan_path: Path, output: Path, sources_yaml: Path | None = None, keep_existing: bool = False) -> Path:
    plan = yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    course_id = plan["course"]
    modules_in = plan["modules"]
    if not modules_in:
        raise ValueError("plan requires at least one module")

    output.mkdir(parents=True, exist_ok=True)
    (output / "concepts").mkdir(exist_ok=True)
    (output / "problems").mkdir(exist_ok=True)
    (output / "assets").mkdir(exist_ok=True)

    meta = CourseMeta(
        schema_version=1,
        id=course_id,
        title=plan["title"],
        title_en=plan.get("title_en"),
        domain=plan.get("domain", "math"),
        language=plan.get("language", "zh"),
        status="draft",
        concept_sections=["definition", "intuition", "example", "counterexample", "misconception"],
        problem_types=["compute", "choice", "judge", "proof", "freeform"],
        verifiers=["sympy"] if plan.get("domain", "math") == "math" else [],
        sources_required=True,
        min_problems_per_concept=plan.get("min_problems_per_concept", 6),
        license=plan.get("license", "CC-BY-NC-SA-4.0"),
        source_course=plan.get("source_course"),
    )
    write_yaml(output / "course.yaml", meta.model_dump(exclude_none=True))

    modules: list[Module] = []
    for module_in in modules_in:
        concepts_in = module_in["concepts"]
        modules.append(
            Module(
                id=module_in["id"],
                title=module_in["title"],
                lectures=[item["lecture"] for item in concepts_in],
                concepts=[item["id"] for item in concepts_in],
                entry_check=[],
                exit_criteria=module_in["exit_criteria"],
            )
        )
    write_yaml(output / "curriculum.yaml", Curriculum(course=course_id, modules=modules).model_dump())

    for module_in in modules_in:
        for concept in module_in["concepts"]:
            sources = concept.get("sources") or default_sources(concept["lecture"])
            body = CONCEPT_TEMPLATE.format(
                concept_id=concept["id"],
                name=concept["name"],
                name_en=concept["name_en"],
                module=module_in["id"],
                prereq=_flow(concept.get("prereq", [])),
                sources=_flow([_flow_source(item) for item in sources]),
                difficulty=concept.get("difficulty", 3),
            )
            concept_path = output / "concepts" / f"{concept['id']}.md"
            problem_path = output / "problems" / f"{concept['id']}.yaml"
            if not (keep_existing and concept_path.exists()):
                concept_path.write_text(body, encoding="utf-8")
            if not (keep_existing and problem_path.exists()):
                write_yaml(problem_path, [])

    if sources_yaml:
        payload = yaml.safe_load(sources_yaml.read_text(encoding="utf-8"))
        by_section = {}
        for module_in in modules_in:
            for concept in module_in["concepts"]:
                section = concept.get("section")
                if section:
                    by_section[str(section)] = concept["name"]
        for lecture in payload.get("lectures", []):
            section = str(lecture.get("section") or "")
            if section in by_section:
                lecture["title_zh"] = by_section[section]
        write_yaml(output / "sources.yaml", payload)
    else:
        write_yaml(output / "sources.yaml", {"course": course_id, "resources": [], "lectures": []})

    write_yaml(output / "glossary.yaml", {"course": course_id, "terms": []})
    write_yaml(output / "review.yaml", {"concepts": [], "problems": []})
    return output


def _flow_source(source: dict) -> str:
    parts = []
    for key, value in source.items():
        if isinstance(value, str):
            parts.append(f'{key}: "{value}"')
        else:
            parts.append(f"{key}: {value}")
    return "{" + ", ".join(parts) + "}"
