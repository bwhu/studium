import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("s0", "s1", "s2", "s3", "sidebar", "text", "dim", "faint", "accent", "link", "code", "add", "del", "warn")


def report():
    node = shutil.which("node")
    assert node, "配色校验依赖 node，请先安装 Node.js"
    script = ROOT / "scripts" / "palette_check.cjs"
    result = subprocess.run([node, str(script)], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def test_every_palette_declares_both_faces():
    data = report()
    assert data["count"] == 7
    assert data["missing"] == []


def test_tokens_are_complete_and_well_formed():
    data = report()
    for row in data["rows"]:
        assert row["invalid"] == [], f"{row['id']} {row['face']} 存在非法色值"
        assert row["tokens"] == 33, f"{row['id']} {row['face']} 的 token 数量为 {row['tokens']}"


def test_contrast_stays_inside_declared_band():
    data = report()
    failures = []
    for row in data["rows"]:
        band = row["band"]
        values = row["values"]
        for key in ("text", "secondary"):
            low, high = band[key]
            if not low <= values[key] <= high:
                failures.append(f"{row['id']} {row['face']} {key}={values[key]:.2f} 不在 [{low}, {high}]")
        for key in ("tertiary", "code", "accent"):
            if values[key] < band[key]:
                failures.append(f"{row['id']} {row['face']} {key}={values[key]:.2f} 低于 {band[key]}")
        if values["link"] < 4.5:
            failures.append(f"{row['id']} {row['face']} link={values['link']:.2f} 低于 4.5")
    assert failures == []


def test_palette_ids_are_unique():
    data = report()
    ids = [row["id"] for row in data["rows"]]
    assert len(ids) == len(set(ids)) * 2


def test_neutral_skin_leads_and_paper_is_the_default():
    data = report()
    assert data["order"][0] == "default", "默认皮肤必须排在第一位"
    assert data["order"][1] == "paper", "纸白必须排在第二位"
    assert data["default"] == "paper", "首次打开与恢复默认都应落在纸白"


def test_storage_failure_does_not_break_appearance():
    node = shutil.which("node")
    assert node, "存储保护校验依赖 node，请先安装 Node.js"
    script = ROOT / "scripts" / "storage_guard_check.cjs"
    result = subprocess.run([node, str(script)], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["ok"] is True, data["errors"]
    assert data["preference"] == "system"
    assert data["paletteId"] == "paper"
    assert data["current"] == {"preference": "dark", "paletteId": "sky"}


def test_sidebar_blocks_stand_out_in_every_skin():
    node = shutil.which("node")
    assert node, "侧栏对比度校验依赖 node，请先安装 Node.js"
    script = ROOT / "scripts" / "sidebar_blocks_check.cjs"
    result = subprocess.run([node, str(script)], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert len(data["rows"]) == 14, "七套皮肤各取浅色与深色两端"
    assert data["minBlock"] >= 12, f"区块底色与侧栏底色差异过小：{data['minBlock']}"
    assert data["minHover"] >= 10, f"悬停与区块底色差异过小：{data['minHover']}"


def test_completed_concepts_use_a_soft_green_in_every_skin():
    node = shutil.which("node")
    assert node, "掌握色校验依赖 node，请先安装 Node.js"
    script = ROOT / "scripts" / "mastery_colors_check.cjs"
    result = subprocess.run([node, str(script)], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["token"] == "--mastery-done", "已掌握状态的圆点必须用专门的掌握色变量"
    assert len(data["rows"]) == 14, "七套皮肤各取浅色与深色两端"
    assert data["minRatio"] >= 3.0, f"掌握色与区块底色对比不足：{data['minRatio']}"
    assert data["minGreenness"] >= 10, f"掌握色不够绿：{data['minGreenness']}"
    assert data["neutralSpread"] <= 4, "默认皮肤是纯黑白灰，掌握色不能带彩"
