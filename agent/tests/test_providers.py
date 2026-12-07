import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def probe(expression: str):
    node = shutil.which("node")
    assert node, "服务商表校验依赖 node，请先安装 Node.js"
    script = (
        f"require({json.dumps(str(ROOT / 'web' / 'providers.js'))});"
        f"const providers = globalThis.StudiumProviders;"
        f"process.stdout.write(JSON.stringify({expression}));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def test_provider_table_is_complete():
    data = probe("providers.PROVIDERS")
    assert len(data) >= 12, "主流服务商至少 12 家"
    ids = [item["id"] for item in data]
    assert len(ids) == len(set(ids)), "服务商标识不能重复"
    for item in data:
        assert item["name"], f"{item['id']} 缺少名称"
        assert item["note"], f"{item['id']} 缺少说明"
        if item["id"] == "custom":
            continue
        url = item["baseUrl"]
        assert url.startswith("https://") or url.startswith("http://localhost"), f"{item['id']} 地址不合法：{url}"
        assert item["models"], f"{item['id']} 没有推荐模型"
        assert item["keyUrl"].startswith("http"), f"{item['id']} 缺少密钥入口"


def test_known_providers_are_present():
    data = probe("providers.PROVIDERS.map((item) => item.id)")
    for name in ("deepseek", "openai", "moonshot", "zhipu", "qwen", "gemini", "anthropic", "openrouter", "siliconflow", "ollama"):
        assert name in data, f"缺少服务商 {name}"


def test_base_url_matching_ignores_trailing_v1():
    data = probe(
        "({"
        "plain: providers.matchByBaseUrl('https://api.deepseek.com') && providers.matchByBaseUrl('https://api.deepseek.com').id,"
        "withV1: providers.matchByBaseUrl('https://api.deepseek.com/v1') && providers.matchByBaseUrl('https://api.deepseek.com/v1').id,"
        "trailing: providers.matchByBaseUrl('https://api.openai.com/v1/') && providers.matchByBaseUrl('https://api.openai.com/v1/').id,"
        "unknown: providers.matchByBaseUrl('https://example.com/v1')"
        "})"
    )
    assert data["plain"] == "deepseek"
    assert data["withV1"] == "deepseek"
    assert data["trailing"] == "openai"
    assert data["unknown"] is None


def test_page_loads_providers_before_app():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert html.index("/assets/providers.js") < html.index("/assets/app.js")
