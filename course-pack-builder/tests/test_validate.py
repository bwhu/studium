from __future__ import annotations

from pathlib import Path

import yaml

from course_pack.compute import ComputeError, compare_values
from course_pack.extract import extract_html
from course_pack.loader import load_course
from course_pack.scaffold import scaffold_course
from course_pack.validate import validate_course


def write_yaml(path: Path, data) -> None:
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def make_course(root: Path, prereq: list[str] | None = None) -> Path:
    root.mkdir()
    (root / "concepts").mkdir()
    (root / "problems").mkdir()
    write_yaml(
        root / "course.yaml",
        {
            "schema_version": 1,
            "id": root.name,
            "title": "测试线性代数",
            "domain": "math",
            "language": "zh",
            "status": "draft",
            "concept_sections": ["definition", "intuition", "example", "counterexample", "misconception"],
            "problem_types": ["compute", "choice", "judge", "proof", "freeform"],
            "verifiers": ["sympy"],
            "sources_required": True,
            "min_problems_per_concept": 3,
            "license": "CC-BY-NC-SA-4.0",
        },
    )
    write_yaml(
        root / "sources.yaml",
        {
            "course": root.name,
            "resources": [
                {
                    "id": "ocw1806",
                    "type": "mit_ocw",
                    "title": "MIT 18.06SC",
                    "url": "https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/",
                    "license": "CC-BY-NC-SA-4.0",
                }
            ],
            "lectures": [{"resource": "ocw1806", "n": 1, "title": "Geometry"}],
        },
    )
    write_yaml(
        root / "curriculum.yaml",
        {
            "course": root.name,
            "modules": [
                {
                    "id": "m1",
                    "title": "模块一",
                    "lectures": [1],
                    "concepts": ["vectors"],
                    "entry_check": [],
                    "exit_criteria": ["能解释向量加法"],
                }
            ],
        },
    )
    (root / "concepts" / "vectors.md").write_text(
        """---
id: vectors
name: 向量
name_en: Vectors
module: m1
prereq: {prereq}
sources:
  - {{kind: notes, resource: ocw1806, lecture: 1, page: 1}}
difficulty: 1
review: approved
---

## definition

向量是有序数对。

## intuition

向量表示位移。

## example

(1, 2) 加 (3, 4) 得 (4, 6)。

## counterexample

不同维数的数组不能直接相加。

## misconception

向量不是单个数字。
""".format(prereq=prereq or []),
        encoding="utf-8",
    )
    problems = [
        {
            "id": "vectors-001",
            "concept": "vectors",
            "type": "compute",
            "difficulty": 1,
            "stem": "计算 2+2",
            "answer_kind": "scalar",
            "answer_expr": "4",
            "answer": "4",
            "verify": {"kind": "sympy", "expr": "2+2", "expect": "4"},
            "transfer": False,
            "sources": [{"kind": "problem_set", "resource": "ocw1806", "lecture": 1, "page": 2}],
            "review": "approved",
        },
        {
            "id": "vectors-002",
            "concept": "vectors",
            "type": "compute",
            "difficulty": 1,
            "stem": "计算 3*3",
            "answer_kind": "scalar",
            "answer_expr": "9",
            "answer": "9",
            "verify": {"kind": "sympy", "expr": "3*3", "expect": "9"},
            "transfer": False,
            "sources": [{"kind": "problem_set", "resource": "ocw1806", "lecture": 1, "page": 2}],
            "review": "approved",
        },
        {
            "id": "vectors-003",
            "concept": "vectors",
            "type": "judge",
            "difficulty": 1,
            "stem": "两个同维向量可以相加。",
            "answer": True,
            "transfer": False,
            "sources": [{"kind": "problem_set", "resource": "ocw1806", "lecture": 1, "page": 2}],
            "review": "approved",
        },
        {
            "id": "vectors-004",
            "concept": "vectors",
            "type": "proof",
            "difficulty": 2,
            "stem": "证明向量加法交换律。",
            "rubric": ["写出分量形式", "逐分量使用实数加法交换律", "得到两个向量相等"],
            "transfer": True,
            "sources": [{"kind": "solution", "resource": "ocw1806", "lecture": 1, "page": 3}],
            "review": "approved",
        },
    ]
    write_yaml(root / "problems" / "vectors.yaml", problems)
    return root


def test_valid_course_passes_strict(tmp_path: Path) -> None:
    course = make_course(tmp_path / "demo")
    report = validate_course(course, strict=True)
    assert report.ok, [issue.model_dump() for issue in report.issues]


def test_missing_source_is_reported(tmp_path: Path) -> None:
    course = make_course(tmp_path / "demo")
    (course / "sources.yaml").write_text(
        yaml.safe_dump({"course": "demo", "resources": [], "lectures": []}), encoding="utf-8"
    )
    report = validate_course(course)
    assert any(issue.code in {"V02", "V07"} for issue in report.issues)


def test_cycle_is_reported(tmp_path: Path) -> None:
    course = make_course(tmp_path / "demo")
    concept = course / "concepts" / "vectors.md"
    text = concept.read_text(encoding="utf-8").replace("prereq: []", "prereq: [vectors]")
    concept.write_text(text, encoding="utf-8")
    report = validate_course(course)
    assert any(issue.code == "V04" for issue in report.issues)


def test_compute_rejects_unsafe_syntax() -> None:
    try:
        compare_values("__import__('os').system('echo x')", "0", "scalar")
    except ComputeError as exc:
        assert "not allowed" in str(exc) or "underscore" in str(exc) or "disallowed" in str(exc)
    else:
        raise AssertionError("unsafe expression was accepted")


def test_matrix_comparison() -> None:
    result = compare_values("[[1,2],[3,4]]", "[[1,2],[3,4]]", "matrix")
    assert result.equal


def test_matrix_product_operator_is_allowed() -> None:
    result = compare_values("Matrix([[1,2],[3,4]]) @ Matrix([[1],[1]])", "Matrix([[3],[7]])", "matrix")
    assert result.equal


def test_matrix_tolerance_is_applied() -> None:
    assert compare_values("[[1.0001,2]]", "[[1,2]]", "matrix", {"absolute": 0.001}).equal
    assert not compare_values("[[1.5,2]]", "[[1,2]]", "matrix", {"absolute": 0.001}).equal


def test_html_extraction_drops_script(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("<html><title>课程</title><body><script>bad()</script><main>正文</main></body></html>", encoding="utf-8")
    text = extract_html(page)
    assert "课程" in text
    assert "正文" in text
    assert "bad()" not in text


def test_scaffold_creates_structure(tmp_path: Path) -> None:
    output = scaffold_course(
        tmp_path / "linalg",
        "linalg",
        "线性代数",
        [("elimination", "消元")],
        [("ocw1806", "https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/", "CC-BY-NC-SA-4.0")],
    )
    assert (output / "course.yaml").exists()
    assert (output / "concepts" / "elimination.md").exists()
    report = validate_course(output)
    assert any(issue.code == "V07" for issue in report.issues)
