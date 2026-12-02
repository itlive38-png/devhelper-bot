"""Bot sozlamalari. Barcha maxfiy qiymatlar .env faylidan o'qiladi."""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


PLACEHOLDER = "BU_YERGA_KIRITING"


def _env(name: str, default: str = "") -> str:
    """O'zgaruvchini o'qiydi. 'BU_YERGA_KIRITING' kabi to'ldirilmagan qiymat bo'sh hisoblanadi."""
    value = (os.getenv(name) or default).strip()
    return "" if PLACEHOLDER in value.upper() else value


def _int_list(raw: str) -> list[int]:
    result: list[int] = []
    for part in raw.replace(" ", "").split(","):
        if part.lstrip("-").isdigit():
            result.append(int(part))
    return result


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: list[int] = field(default_factory=list)
    db_path: Path = BASE_DIR / "data" / "bot.db"

    anthropic_api_key: str = ""
    ai_model: str = "claude-haiku-5-5"
    ai_max_tokens: int = 1500
    ai_history_size: int = 6  # nechta oldingi xabar eslab qolinadi

    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    ai_provider_raw: str = "auto"  # auto | gemini | anthropic

    log_level: str = "INFO"

    # Webhook rejimi: manzil berilsa (Render buni RENDER_EXTERNAL_URL orqali o'zi beradi)
    webhook_base: str = ""
    port: int = 8080

    @property
    def ai_provider(self) -> str:
        """Qaysi AI ishlatiladi. auto: Gemini kaliti bo'lsa Gemini, aks holda Claude."""
        raw = self.ai_provider_raw.lower()
        if raw == "gemini" and self.gemini_api_key:
            return "gemini"
        if raw == "anthropic" and self.anthropic_api_key:
            return "anthropic"
        if self.gemini_api_key:
            return "gemini"
        if self.anthropic_api_key:
            return "anthropic"
        return ""

    @property
    def ai_available(self) -> bool:
        return bool(self.ai_provider)

    @property
    def webhook_secret(self) -> str:
        """Telegram so'rovlarini tekshirish uchun maxfiy kalit (tokendan hosil qilinadi)."""
        return hashlib.sha256(f"webhook:{self.bot_token}".encode()).hexdigest()[:48]


def load_config() -> Config:
    token = _env("BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "BOT_TOKEN kiritilmagan. Railway -> Variables bo'limida BOT_TOKEN qiymatini "
            "@BotFather bergan token bilan almashtiring."
        )

    db_path = os.getenv("DB_PATH", "").strip()
    return Config(
        bot_token=token,
        admin_ids=_int_list(_env("ADMIN_IDS")),
        db_path=Path(db_path) if db_path else BASE_DIR / "data" / "bot.db",
        anthropic_api_key=_env("ANTHROPIC_API_KEY"),
        ai_model=os.getenv("AI_MODEL", "claude-haiku-5-5").strip(),
        ai_max_tokens=int(os.getenv("AI_MAX_TOKENS", "1500")),
        ai_history_size=int(os.getenv("AI_HISTORY_SIZE", "6")),
        gemini_api_key=_env("GEMINI_API_KEY") or _env("GOOGLE_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-flash-latest").strip(),
        ai_provider_raw=os.getenv("AI_PROVIDER", "auto").strip(),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        webhook_base=(os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip(),
        port=int(os.getenv("PORT", "8080")),
    )
