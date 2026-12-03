from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from . import __version__
from .extract import extract_manifest
from .intake import intake
from .ocw import build_index, write_sources
from .report import report_course
from .review import approve_all, write_review
from .scaffold import scaffold_course, scaffold_from_plan
from .validate import format_report, validate_course

def _pairs(values: list[str], label: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise SystemExit(f"{label} must use key=value: {value}")
        key, item = value.split("=", 1)
        result[key] = item
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="course-pack")
    parser.add_argument("--version", action="version", version=f"course-pack {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    intake_parser = sub.add_parser("intake", help="download open course resources and write a manifest")
    intake_parser.add_argument("--course-id", required=True)
    intake_parser.add_argument("--out", type=Path, required=True)
    intake_parser.add_argument("--source", action="append", default=[], help="resource-id=url")
    intake_parser.add_argument("--license", action="append", default=[], help="resource-id=license")

    extract_parser = sub.add_parser("extract", help="extract text from downloaded HTML, PDF and subtitles")
    extract_parser.add_argument("manifest", type=Path)
    extract_parser.add_argument("--out", type=Path)
    extract_parser.add_argument("--suffix", action="append", default=[], help="file suffix to extract, repeatable")

    index_parser = sub.add_parser("index", help="build a lecture index from an unpacked open course")
    index_parser.add_argument("manifest", type=Path)
    index_parser.add_argument("--sources-out", type=Path, help="course pack root that receives sources.yaml")
    index_parser.add_argument("--course-id")

    scaffold_parser = sub.add_parser("scaffold", help="create a draft Course Pack skeleton")
    scaffold_parser.add_argument("--course-id")
    scaffold_parser.add_argument("--title")
    scaffold_parser.add_argument("--plan", type=Path, help="course structure plan")
    scaffold_parser.add_argument("--sources-from", type=Path, help="index.json produced by the index command")
    scaffold_parser.add_argument("--out", type=Path, required=True)
    scaffold_parser.add_argument("--keep-existing", action="store_true", help="keep existing concept and problem files")
    scaffold_parser.add_argument("--concept", action="append", default=[], help="concept-id=名称")
    scaffold_parser.add_argument("--source", action="append", default=[], help="resource-id=url")
    scaffold_parser.add_argument("--license", action="append", default=[], help="resource-id=license")
    scaffold_parser.add_argument("--domain", default="math")
    scaffold_parser.add_argument("--language", default="zh")
    scaffold_parser.add_argument("--license-default", default="CC-BY-NC-SA-4.0")
    scaffold_parser.add_argument("--source-course")

    validate_parser = sub.add_parser("validate", help="validate a Course Pack")
    validate_parser.add_argument("path", type=Path)
    validate_parser.add_argument("--strict", action="store_true")
    validate_parser.add_argument("--json", action="store_true")

    publish_parser = sub.add_parser("publish", help="run strict validation and mark a course ready")
    publish_parser.add_argument("path", type=Path)

    report_parser = sub.add_parser("report", help="print course asset counts and review coverage")
    report_parser.add_argument("path", type=Path)

    review_parser = sub.add_parser("review", help="build review.yaml from the current course assets")
    review_parser.add_argument("path", type=Path)
    review_parser.add_argument("--approve", action="store_true", help="mark every asset approved")
    review_parser.add_argument("--by", default="model-self-check")
    review_parser.add_argument("--note", default="判分自洽、来源锚点与题量已核对")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "intake":
        sources = _pairs(args.source, "source")
        licenses = _pairs(args.license, "license")
        entries = [(rid, url, licenses.get(rid, "see-source")) for rid, url in sources.items()]
        path = intake(args.course_id, args.out, entries)
        print(path)
        return 0

    if args.command == "extract":
        path = extract_manifest(args.manifest, args.out, args.suffix or None)
        print(path)
        return 0

    if args.command == "index":
        index = build_index(args.manifest)
        print(args.manifest.parent / "index.json")
        if args.sources_out:
            print(write_sources(args.sources_out, index, args.course_id or index["course"]))
        return 0

    if args.command == "scaffold":
        if args.plan:
            sources_yaml = None
            if args.sources_from:
                index = json.loads(args.sources_from.read_text(encoding="utf-8"))
                args.out.mkdir(parents=True, exist_ok=True)
                sources_yaml = write_sources(args.out, index, args.course_id or index["course"])
            path = scaffold_from_plan(args.plan, args.out, sources_yaml, keep_existing=args.keep_existing)
            print(path)
            return 0
        if not args.course_id or not args.title:
            raise SystemExit("scaffold requires --course-id and --title unless --plan is given")
        concepts = []
        for value in args.concept:
            if "=" not in value:
                raise SystemExit(f"concept must use id=名称: {value}")
            concepts.append(tuple(value.split("=", 1)))
        sources = [(rid, url, _pairs(args.license, "license").get(rid, args.license_default)) for rid, url in _pairs(args.source, "source").items()]
        path = scaffold_course(
            args.out,
            args.course_id,
            args.title,
            concepts,
            sources,
            domain=args.domain,
            language=args.language,
            license_name=args.license_default,
            source_course=args.source_course,
        )
        print(path)
        return 0

    if args.command == "validate":
        report = validate_course(args.path, strict=args.strict)
        if args.json:
            print(report.model_dump_json(indent=2))
        else:
            print(format_report(report))
        return 0 if report.ok else 1

    if args.command == "publish":
        report = validate_course(args.path, strict=True)
        if not report.ok:
            print(format_report(report))
            return 1
        course_path = args.path / "course.yaml"
        data = yaml.safe_load(course_path.read_text(encoding="utf-8"))
        data["status"] = "ready"
        course_path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        print(f"published {report.course_id}")
        return 0

    if args.command == "report":
        print(json.dumps(report_course(args.path), ensure_ascii=False, indent=2))
        return 0

    if args.command == "review":
        if args.approve:
            approved = approve_all(args.path, args.by, args.note)
            print(json.dumps(approved, ensure_ascii=False))
        else:
            print(write_review(args.path))
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
