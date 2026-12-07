from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server.config import load_config
from server.db import Database
from server.llm_proxy import LlmNotConfigured, LlmProxy
from server.main import create_app
from server.settings import SettingsError, SettingsService, mask_key


ROOT = Path(__file__).resolve().parent.parent


def build_config(db_config, env_key: str = ""):
    base = load_config(root=ROOT)
    return replace(
        base,
        database=db_config,
        data_dir=ROOT / "data",
        courses_dir=ROOT / "courses",
        env_api_key=env_key,
        llm=replace(base.llm, api_key=""),
    )


def test_mask_key() -> None:
    assert mask_key("") == ""
    assert mask_key("short") == "*****"
    masked = mask_key("sk-1234567890abcdef")
    assert masked.startswith("sk-1")
    assert masked.endswith("cdef")
    assert "234567890ab" not in masked


def test_save_and_resolve(db_config, db: Database) -> None:
    service = SettingsService(db, build_config(db_config))
    assert service.resolve().configured is False
    assert service.public_view()["source"] == "none"
    view = service.update(api_key="sk-abcdefgh12345678", model="deepseek-reasoner", price_in=1.0, price_out=2.0)
    assert view["configured"] is True
    assert view["source"] == "database"
    assert view["model"] == "deepseek-reasoner"
    assert view["price_in"] == 1.0
    assert "abcdefgh" not in view["api_key_masked"]
    current = service.resolve()
    assert current.api_key == "sk-abcdefgh12345678"


def test_precedence_and_clear(db_config, db: Database) -> None:
    config = build_config(db_config, env_key="sk-from-environment")
    service = SettingsService(db, config)
    assert service.resolve().source == "environment"
    service.update(api_key="sk-from-database-0001")
    assert service.resolve().source == "database"
    view = service.update(clear_api_key=True)
    assert view["source"] == "environment"
    assert view["api_key_masked"] == mask_key("sk-from-environment")


def test_validation(db_config, db: Database) -> None:
    service = SettingsService(db, build_config(db_config))
    with pytest.raises(SettingsError):
        service.update(api_key="short")
    with pytest.raises(SettingsError):
        service.update(api_key="sk-with space in key")
    with pytest.raises(SettingsError):
        service.update(base_url="ftp://example.com")
    with pytest.raises(SettingsError):
        service.update(model="  ")
    with pytest.raises(SettingsError):
        service.update(price_in=-1)


def test_proxy_requires_key(db_config, db: Database) -> None:
    service = SettingsService(db, build_config(db_config))
    proxy = LlmProxy(service, db)
    with pytest.raises(LlmNotConfigured):
        proxy.resolve()
    service.update(api_key="sk-proxy-check-0001")
    assert proxy.resolve().api_key == "sk-proxy-check-0001"


def test_estimated_billing_counts_output_only(db_config, db: Database) -> None:
    service = SettingsService(db, build_config(db_config))
    service.update(api_key="sk-billing-check-0001", price_in=1.0, price_out=2.0)
    db.sessions.create("s-1", "linalg")
    proxy = LlmProxy(service, db)
    llm = proxy.resolve()
    payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": "很长的一段输入" * 200}]}
    proxy._record(llm, "s-1", None, "chat", "deepseek-chat", None, payload, "简短输出", 12)
    calls = db.billing.session_calls("s-1")
    assert len(calls) == 1
    call = calls[0]
    assert bool(call.estimated) is True
    assert call.completion_tokens == len("简短输出") // 2
    assert call.prompt_tokens > call.completion_tokens
    assert call.cost == pytest.approx((call.prompt_tokens * 1.0 + call.completion_tokens * 2.0) / 1_000_000)


def test_settings_api(db_config, db: Database) -> None:
    app = create_app(build_config(db_config))
    with TestClient(app) as client:
        first = client.get("/api/settings")
        assert first.status_code == 200
        assert first.json()["configured"] is False

        saved = client.put(
            "/api/settings",
            json={"api_key": "sk-api-roundtrip-0001", "model": "deepseek-chat", "base_url": "https://api.deepseek.com/"},
        )
        assert saved.status_code == 200
        body = saved.json()
        assert body["configured"] is True
        assert body["source"] == "database"
        assert body["base_url"] == "https://api.deepseek.com"
        assert "roundtrip" not in saved.text

        health = client.get("/health").json()
        assert health["llm_configured"] is True
        assert health["llm_key_source"] == "database"

        bad = client.put("/api/settings", json={"api_key": "bad"})
        assert bad.status_code == 400
        assert "8" in bad.text

        cleared = client.put("/api/settings", json={"clear_api_key": True})
        assert cleared.json()["configured"] is False
