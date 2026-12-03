from __future__ import annotations

import math
from dataclasses import dataclass

from .config import AppConfig
from .db import Database


KEY_API_KEY = "llm.api_key"
KEY_MODEL = "llm.model"
KEY_BASE_URL = "llm.base_url"
KEY_PRICE_IN = "llm.price_in"
KEY_PRICE_OUT = "llm.price_out"

SETTING_KEYS = (KEY_API_KEY, KEY_MODEL, KEY_BASE_URL, KEY_PRICE_IN, KEY_PRICE_OUT)


class SettingsError(ValueError):
    pass


@dataclass(frozen=True)
class LlmSettings:
    api_key: str
    base_url: str
    model: str
    price_in: float
    price_out: float
    source: str

    @property
    def configured(self) -> bool:
        return bool(self.api_key)


def mask_key(api_key: str) -> str:
    if not api_key:
        return ""
    if len(api_key) <= 8:
        return "*" * len(api_key)
    return f"{api_key[:4]}{'*' * 6}{api_key[-4:]}"


def _coerce_float(raw: str | None, fallback: float) -> float:
    if raw is None or raw == "":
        return fallback
    return float(raw)


class SettingsService:
    def __init__(self, db: Database, config: AppConfig):
        self.db = db
        self.config = config

    def resolve(self) -> LlmSettings:
        stored = self.db.settings.load(list(SETTING_KEYS))
        api_key = stored.get(KEY_API_KEY, "")
        source = "database"
        if not api_key:
            api_key = self.config.env_api_key
            source = "environment"
        if not api_key:
            api_key = self.config.llm.api_key
            source = "config"
        if not api_key:
            source = "none"
        return LlmSettings(
            api_key=api_key,
            base_url=stored.get(KEY_BASE_URL) or self.config.llm.base_url,
            model=stored.get(KEY_MODEL) or self.config.llm.model,
            price_in=_coerce_float(stored.get(KEY_PRICE_IN), self.config.llm.price_in),
            price_out=_coerce_float(stored.get(KEY_PRICE_OUT), self.config.llm.price_out),
            source=source,
        )

    def public_view(self) -> dict:
        current = self.resolve()
        return {
            "configured": current.configured,
            "source": current.source,
            "api_key_masked": mask_key(current.api_key),
            "model": current.model,
            "base_url": current.base_url,
            "price_in": current.price_in,
            "price_out": current.price_out,
        }

    def update(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        price_in: float | None = None,
        price_out: float | None = None,
        clear_api_key: bool = False,
    ) -> dict:
        if clear_api_key:
            self.db.settings.remove(KEY_API_KEY)
        if api_key is not None:
            cleaned = api_key.strip()
            if cleaned:
                if len(cleaned) < 8:
                    raise SettingsError("密钥长度不足 8 个字符")
                if any(char.isspace() for char in cleaned):
                    raise SettingsError("密钥不能包含空白字符")
                self.db.settings.put(KEY_API_KEY, cleaned)
        if model is not None:
            cleaned_model = model.strip()
            if not cleaned_model:
                raise SettingsError("模型名不能为空")
            if any(char.isspace() for char in cleaned_model):
                raise SettingsError("模型名不能包含空白字符")
            self.db.settings.put(KEY_MODEL, cleaned_model)
        if base_url is not None:
            cleaned_url = base_url.strip().rstrip("/")
            if not cleaned_url.startswith(("http://", "https://")):
                raise SettingsError("接口地址必须以 http:// 或 https:// 开头")
            self.db.settings.put(KEY_BASE_URL, cleaned_url)
        if price_in is not None:
            if not math.isfinite(price_in) or price_in < 0:
                raise SettingsError("输入单价必须是非负有限数")
            self.db.settings.put(KEY_PRICE_IN, repr(float(price_in)))
        if price_out is not None:
            if not math.isfinite(price_out) or price_out < 0:
                raise SettingsError("输出单价必须是非负有限数")
            self.db.settings.put(KEY_PRICE_OUT, repr(float(price_out)))
        return self.public_view()
