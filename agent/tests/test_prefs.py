import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def probe(expression: str):
    node = shutil.which("node")
    assert node, "前端偏好校验依赖 node，请先安装 Node.js"
    script = (
        f"require({json.dumps(str(ROOT / 'web' / 'prefs.js'))});"
        f"const prefs = globalThis.StudiumPrefs;"
        f"process.stdout.write(JSON.stringify({expression}));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def test_defaults_are_allowed_values():
    data = probe("({ options: prefs.OPTIONS, defaults: prefs.DEFAULTS })")
    for key, allowed in data["options"].items():
        assert data["defaults"][key] in allowed, f"{key} 的默认值不在可选值里"


def test_normalize_drops_values_it_does_not_know():
    data = probe("prefs.normalize({ reading: 'tiny', motion: 'loud', trace: 'folded', sendKey: 'enter' })")
    assert data["reading"] == "normal"
    assert data["motion"] == "system"
    assert data["trace"] == "folded"
    assert data["sendKey"] == "enter"


def test_normalize_fills_every_missing_key():
    data = probe("prefs.normalize({ trace: 'hidden' })")
    assert data == {"reading": "normal", "motion": "system", "trace": "hidden", "sendKey": "enter"}


def test_page_loads_prefs_before_app():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    prefs_at = html.index("/assets/prefs.js")
    app_at = html.index("/assets/app.js")
    assert prefs_at < app_at


def test_settings_panels_match_tabs():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    for name in ("general", "model", "about"):
        assert f'data-settings-tab="{name}"' in html
        assert f'id="settings-{name}"' in html
