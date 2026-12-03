from __future__ import annotations

import json
from pathlib import Path

from bs4 import BeautifulSoup
from pypdf import PdfReader


DEFAULT_SUFFIXES = (".pdf", ".srt", ".vtt")


def extract_html(path: Path) -> str:
    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    body = soup.find("main") or soup.find("article") or soup.body or soup
    text = body.get_text("\n", strip=True)
    return f"# {title}\n\n{text}" if title else text


def extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = []
    for index, page in enumerate(reader.pages, start=1):
        pages.append(f"## page {index}\n\n{page.extract_text() or ''}")
    return "\n\n".join(pages)


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".html", ".htm"}:
        return extract_html(path)
    if suffix == ".pdf":
        return extract_pdf(path)
    if suffix in {".txt", ".md", ".vtt", ".srt"}:
        return path.read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"unsupported extraction format: {path.suffix}")


def _entries(manifest: dict) -> list[dict]:
    entries: list[dict] = []
    for resource in manifest["resources"]:
        files = resource.get("files")
        if not files:
            path = Path(resource["path"])
            entries.append({"resource": resource["id"], "path": path, "rel": path.name})
            continue
        for item in files:
            entries.append({"resource": resource["id"], "path": Path(item["path"]), "rel": item["rel"]})
    return entries


def _output_name(resource_id: str, rel: str) -> str:
    flattened = rel.replace("\\", "/").replace("/", "__")
    return f"{resource_id}__{flattened}.txt"


def extract_manifest(manifest_path: Path, output_dir: Path | None = None, suffixes: list[str] | None = None) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    allowed = tuple(item.lower() for item in suffixes) if suffixes else DEFAULT_SUFFIXES
    destination = output_dir or manifest_path.parent / "extracted"
    destination.mkdir(parents=True, exist_ok=True)
    results = []
    for entry in _entries(manifest):
        source_path = entry["path"]
        if source_path.suffix.lower() not in allowed:
            results.append({"resource": entry["resource"], "rel": entry["rel"], "skipped": "suffix not requested"})
            continue
        try:
            text = extract_text(source_path)
        except ValueError as exc:
            results.append({"resource": entry["resource"], "rel": entry["rel"], "skipped": str(exc)})
            continue
        text_path = destination / _output_name(entry["resource"], entry["rel"])
        text_path.write_text(text, encoding="utf-8")
        results.append(
            {
                "resource": entry["resource"],
                "rel": entry["rel"],
                "source": str(source_path),
                "text": str(text_path),
                "characters": len(text),
            }
        )
    result_path = destination / "extraction.json"
    result_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return result_path
