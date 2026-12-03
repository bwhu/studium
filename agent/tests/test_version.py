from __future__ import annotations

import re
import tomllib
from pathlib import Path

from server import __version__
from server.main import create_app

ROOT = Path(__file__).resolve().parent.parent


def test_version_is_semantic():
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)


def test_pyproject_reads_the_single_source():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["dynamic"] == ["version"]
    assert data["tool"]["setuptools"]["dynamic"]["version"]["attr"] == "server.__version__"


def test_course_pack_shares_the_release_line():
    source = (ROOT.parent / "course-pack-builder" / "course_pack" / "__init__.py").read_text(encoding="utf-8")
    found = re.search(r'__version__ = "([^"]+)"', source)
    assert found, "course_pack.__version__ is missing"
    assert found.group(1) == __version__


def test_app_reports_version_and_health_route():
    app = create_app()
    assert app.version == __version__
    assert any(route.path == "/health" for route in app.routes)
