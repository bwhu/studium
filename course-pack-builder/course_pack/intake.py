from __future__ import annotations

import hashlib
import json
import mimetypes
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx


USER_AGENT = "course-pack-builder/0.1 (local educational archive)"
ARCHIVE_SUFFIXES = {".zip"}
DOWNLOAD_TIMEOUT = 300.0


def _filename_for(url: str, content_type: str) -> str:
    suffix = Path(urlparse(url).path).suffix
    if suffix:
        return f"source{suffix}"
    guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
    return f"source{guessed or '.bin'}"


def _robots_allowed(client: httpx.Client, url: str) -> bool:
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        response = client.get(robots_url, timeout=10.0)
    except httpx.HTTPError:
        return True
    if response.status_code >= 400:
        return True
    parser = RobotFileParser()
    parser.parse(response.text.splitlines())
    return parser.can_fetch(USER_AGENT, url)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_archive(path: Path, content_type: str) -> bool:
    if path.suffix.lower() in ARCHIVE_SUFFIXES:
        return True
    return "zip" in content_type.lower()


def _unpack_archive(archive: Path, target: Path) -> list[dict]:
    root = target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    files: list[dict] = []
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            if member.is_dir():
                continue
            extracted = (target / member.filename).resolve()
            if root != extracted and root not in extracted.parents:
                raise RuntimeError(f"archive member escapes target directory: {member.filename}")
        bundle.extractall(target)
    for member_path in sorted(target.rglob("*")):
        if not member_path.is_file():
            continue
        files.append(
            {
                "path": str(member_path.resolve()),
                "rel": member_path.relative_to(target).as_posix(),
                "sha256": _sha256(member_path),
                "bytes": member_path.stat().st_size,
                "suffix": member_path.suffix.lower(),
            }
        )
    return files


def download_source(client: httpx.Client, resource_id: str, url: str, destination: Path) -> dict:
    if not _robots_allowed(client, url):
        raise RuntimeError(f"robots.txt disallows download: {url}")
    response = client.get(url, follow_redirects=True, timeout=DOWNLOAD_TIMEOUT)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "application/octet-stream")
    filename = _filename_for(str(response.url), content_type)
    resource_dir = destination / resource_id
    resource_dir.mkdir(parents=True, exist_ok=True)
    path = resource_dir / filename
    path.write_bytes(response.content)
    entry = {
        "id": resource_id,
        "url": str(response.url),
        "requested_url": url,
        "content_type": content_type,
        "path": str(path.resolve()),
        "sha256": _sha256(path),
        "bytes": len(response.content),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
    }
    if _is_archive(path, content_type):
        unpacked = resource_dir / "unpacked"
        entry["files"] = _unpack_archive(path, unpacked)
        entry["file_count"] = len(entry["files"])
        entry["archive_bytes"] = entry["bytes"]
        entry["bytes"] = sum(item["bytes"] for item in entry["files"])
    return entry


def intake(course_id: str, output_root: Path, sources: list[tuple[str, str, str]]) -> Path:
    destination = output_root / course_id
    destination.mkdir(parents=True, exist_ok=True)
    manifest_entries: list[dict] = []
    with httpx.Client(headers={"User-Agent": USER_AGENT}) as client:
        for resource_id, url, license_name in sources:
            entry = download_source(client, resource_id, url, destination)
            entry["license"] = license_name
            manifest_entries.append(entry)
    manifest = {
        "course": course_id,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "resources": manifest_entries,
    }
    manifest_path = destination / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path
