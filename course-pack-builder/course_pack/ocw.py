from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import yaml
from bs4 import BeautifulSoup

from .models import Lecture, Resource, SourceIndex


SES_FILE = re.compile(r"MIT18_06SCF11_Ses(\d+)\.(\d+)(sum|prob|sol)\.pdf", re.IGNORECASE)
SES_MARK = re.compile(r"ses(\d+)-(\d+)")

UNITS = {
    "ax-b-and-the-four-subspaces": {
        "unit": 1,
        "title": "Ax=b and the Four Subspaces",
        "title_zh": "Ax=b 与四个子空间",
    },
    "least-squares-determinants-and-eigenvalues": {
        "unit": 2,
        "title": "Least Squares, Determinants and Eigenvalues",
        "title_zh": "最小二乘、行列式与特征值",
    },
    "positive-definite-matrices-and-applications": {
        "unit": 3,
        "title": "Positive Definite Matrices and Applications",
        "title_zh": "正定矩阵与应用",
    },
}


def _resource_and_root(manifest_path: Path) -> tuple[dict, Path]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    resource = manifest["resources"][0]
    base = Path(resource["path"]).parent / "unpacked"
    if not base.is_dir():
        raise RuntimeError(f"unpacked directory missing: {base}")
    return resource, base


def _ses_table(base: Path) -> dict[tuple[int, int], dict[str, str]]:
    table: dict[tuple[int, int], dict[str, str]] = {}
    for path in sorted((base / "static_resources").iterdir()):
        match = SES_FILE.search(path.name)
        if not match:
            continue
        key = (int(match.group(1)), int(match.group(2)))
        table.setdefault(key, {})[match.group(3).lower()] = path.relative_to(base).as_posix()
    return table


def _captions(base: Path) -> dict[str, str]:
    captions: dict[str, str] = {}
    for path in sorted((base / "static_resources").glob("*.vtt")):
        parts = path.stem.rsplit("_", 1)
        if len(parts) == 2:
            captions[parts[1]] = path.relative_to(base).as_posix()
    return captions


def _videos(base: Path) -> tuple[dict[str, str], dict[str, str]]:
    by_title: dict[str, str] = {}
    by_dir: dict[str, str] = {}
    for item in sorted((base / "resources").iterdir()):
        data_file = item / "data.json"
        if not data_file.is_file():
            continue
        data = json.loads(data_file.read_text(encoding="utf-8"))
        metadata = data.get("video_metadata") or {}
        youtube_id = metadata.get("youtube_id")
        if not youtube_id:
            continue
        by_dir[item.name] = youtube_id
        title = (data.get("title") or "").strip()
        if title:
            by_title[title.lower()] = youtube_id
    return by_title, by_dir


def _page_title(page: Path) -> str:
    soup = BeautifulSoup(page.read_bytes(), "html.parser")
    if soup.title:
        candidate = soup.title.get_text(" ", strip=True).split("|")[0].strip()
        if candidate and candidate.lower() != "linear algebra":
            return candidate
    heading = soup.find("h1")
    if heading:
        text = heading.get_text(" ", strip=True)
        if text.lower() != "linear algebra":
            return text
    heading = soup.find("h2")
    if heading:
        return heading.get_text(" ", strip=True)
    return page.parent.name


def _transcript_pdfs(base: Path) -> dict[str, str]:
    pdfs: dict[str, str] = {}
    for path in sorted((base / "static_resources").glob("*.pdf")):
        if SES_FILE.search(path.name):
            continue
        parts = path.stem.rsplit("_", 1)
        if len(parts) == 2 and len(parts[1]) == 11:
            pdfs[parts[1]] = path.relative_to(base).as_posix()
    return pdfs


def _page_dirs(page: Path) -> list[str]:
    html = page.read_text(encoding="utf-8", errors="replace")
    return sorted(set(re.findall(r"/resources/([a-z0-9][a-z0-9-]*)/", html)))


def _pages(base: Path, by_dir: dict[str, str]) -> list[dict]:
    pages: list[dict] = []
    for page in sorted((base / "pages").glob("*/*/index.html")):
        unit_slug = page.parent.parent.name
        if unit_slug not in UNITS:
            continue
        html = page.read_text(encoding="utf-8", errors="replace")
        marks = sorted({(int(unit), int(num)) for unit, num in SES_MARK.findall(html)})
        if not marks:
            continue
        if len(marks) > 1:
            raise RuntimeError(f"page {page} matches multiple sessions: {marks}")
        unit, num = marks[0]
        candidates = [by_dir[item] for item in _page_dirs(page) if item in by_dir]
        pages.append(
            {
                "unit": unit,
                "num": num,
                "unit_slug": unit_slug,
                "slug": page.parent.name,
                "page": page.relative_to(base).as_posix(),
                "title": _page_title(page),
                "video_ids": candidates,
            }
        )
    return pages


def build_index(manifest_path: Path) -> dict:
    resource, base = _resource_and_root(manifest_path)
    ses = _ses_table(base)
    captions = _captions(base)
    transcript_pdfs = _transcript_pdfs(base)
    by_title, by_dir = _videos(base)
    pages = _pages(base, by_dir)
    pages.sort(key=lambda item: (item["unit"], item["num"]))

    lectures: list[dict] = []
    for order, page in enumerate(pages, start=1):
        key = (page["unit"], page["num"])
        files = ses.get(key, {})
        video_id = None
        for candidate in page["video_ids"]:
            if candidate in captions:
                video_id = candidate
                break
        if not video_id and page["video_ids"]:
            video_id = page["video_ids"][0]
        if not video_id:
            video_id = by_title.get(page["title"].lower())
        lectures.append(
            {
                "n": order,
                "lecture": f"{page['unit']}.{page['num']}",
                "unit": page["unit"],
                "num": page["num"],
                "title": page["title"],
                "slug": page["slug"],
                "page": page["page"],
                "summary": files.get("sum"),
                "problem": files.get("prob"),
                "solution": files.get("sol"),
                "transcript": captions.get(video_id) if video_id else None,
                "transcript_pdf": transcript_pdfs.get(video_id) if video_id else None,
                "video_id": video_id,
            }
        )

    index = {
        "course": manifest_path.parent.name,
        "resource": resource["id"],
        "license": resource.get("license", "see-source"),
        "url": resource["url"],
        "archive_sha256": resource["sha256"],
        "retrieved_at": resource["retrieved_at"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(base),
        "units": [
            {"unit": meta["unit"], "slug": slug, "title": meta["title"], "title_zh": meta["title_zh"]}
            for slug, meta in UNITS.items()
        ],
        "lectures": lectures,
    }
    output = manifest_path.parent / "index.json"
    output.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    return index


def write_sources(course_root: Path, index: dict, course_id: str) -> Path:
    titles_zh = {item["slug"]: item["title_zh"] for item in index["units"]}
    resources = [
        Resource(
            id=index["resource"],
            type="mit_ocw",
            title="MIT 18.06SC Linear Algebra",
            url=index["url"],
            license=index["license"],
            retrieved_at=str(index["retrieved_at"])[:10],
        )
    ]
    lectures = [
        Lecture(resource=index["resource"], n=item["n"], title=item["title"], video_id=item["video_id"])
        for item in index["lectures"]
    ]
    source_index = SourceIndex(course=course_id, resources=resources, lectures=lectures)
    payload = source_index.model_dump()
    for entry, lecture in zip(payload["lectures"], index["lectures"]):
        entry["section"] = f"{lecture['unit']}.{lecture['num']}"
        entry["title_zh"] = titles_zh.get(lecture["slug"], "")
        entry["summary"] = lecture["summary"]
        entry["problem"] = lecture["problem"]
        entry["solution"] = lecture["solution"]
        entry["transcript"] = lecture["transcript"]
        entry["transcript_pdf"] = lecture["transcript_pdf"]
    output = course_root / "sources.yaml"
    output.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return output
