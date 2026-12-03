from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from .db import DbConfig, from_mapping


@dataclass(frozen=True)
class LlmConfig:
    base_url: str
    api_key: str
    model: str
    price_in: float
    price_out: float


@dataclass(frozen=True)
class AppConfig:
    root: Path
    courses_dir: Path
    data_dir: Path
    web_dir: Path
    database: DbConfig
    host: str
    port: int
    proxy_host: str
    proxy_port: int
    llm: LlmConfig
    env_api_key: str
    core_command: tuple[str, ...]
    max_steps: int
    idle_timeout: float
    context_budget: int
    tool_result_chars: int


def _deep_merge(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _read_raw(config_path: Path) -> dict:
    raw: dict = {}
    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as handle:
            raw = yaml.safe_load(handle) or {}
    local_path = config_path.with_name("config.local.yaml")
    if local_path.exists():
        with local_path.open("r", encoding="utf-8") as handle:
            raw = _deep_merge(raw, yaml.safe_load(handle) or {})
    return raw


def load_config(path: Path | None = None, root: Path | None = None) -> AppConfig:
    project_root = (root or Path(__file__).resolve().parent.parent).resolve()
    config_path = path or project_root / "config.yaml"
    raw = _read_raw(config_path)
    llm = raw.get("llm") or {}
    price = llm.get("price") or {}
    server = raw.get("server") or {}
    proxy = raw.get("proxy") or {}
    core = raw.get("core") or {}
    context = raw.get("context") or {}
    api_key = ""  # 密钥不入配置文件，运行时从数据库或环境变量解析
    return AppConfig(
        root=project_root,
        courses_dir=(project_root / (raw.get("courses_dir") or "courses")).resolve(),
        data_dir=(project_root / (raw.get("data_dir") or "data")).resolve(),
        web_dir=(project_root / "web").resolve(),
        database=from_mapping(raw.get("database")),
        host=str(server.get("host", "127.0.0.1")),
        port=int(server.get("port", 8000)),
        proxy_host=str(proxy.get("host", "127.0.0.1")),
        proxy_port=int(proxy.get("port", 8000)),
        llm=LlmConfig(
            base_url=str(llm.get("base_url", "https://api.deepseek.com")),
            api_key=api_key,
            model=str(llm.get("model", "deepseek-chat")),
            price_in=float(price.get("in", 0.0)),
            price_out=float(price.get("out", 0.0)),
        ),
        env_api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
        core_command=tuple(core.get("command") or ["python", "-m", "core.main"]),
        max_steps=int(core.get("max_steps", 40)),
        idle_timeout=float(core.get("timeout_s", 300)),
        context_budget=int(context.get("budget_tokens", 48000)),
        tool_result_chars=int(context.get("tool_result_chars", 12000)),
    )
