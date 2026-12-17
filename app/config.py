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
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    ai_provider_raw: str = "auto"  # auto | gemini | groq | openrouter | anthropic (birinchi bo'ladigani)

    log_level: str = "INFO"

    # Webhook rejimi: manzil berilsa (Render buni RENDER_EXTERNAL_URL orqali o'zi beradi)
    webhook_base: str = ""
    port: int = 8080

    @property
    def ai_providers(self) -> list[str]:
        """Kaliti berilgan provayderlar navbati. AI_PROVIDER ko'rsatilsa, u birinchi bo'ladi."""
        keys = {
            "gemini": self.gemini_api_key,
            "groq": self.groq_api_key,
            "openrouter": self.openrouter_api_key,
            "anthropic": self.anthropic_api_key,
        }
        order = [name for name in keys if keys[name]]
        preferred = self.ai_provider_raw.lower()
        if preferred in order:
            order.remove(preferred)
            order.insert(0, preferred)
        return order

    @property
    def ai_provider(self) -> str:
        """Asosiy (birinchi) AI provayder."""
        return self.ai_providers[0] if self.ai_providers else ""

    @property
    def ai_available(self) -> bool:
        return bool(self.ai_providers)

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
        groq_api_key=_env("GROQ_API_KEY"),
        groq_model=_env("GROQ_MODEL", "openai/gpt-oss-120b"),
        openrouter_api_key=_env("OPENROUTER_API_KEY"),
        openrouter_model=_env("OPENROUTER_MODEL", "openrouter/free"),
        ai_provider_raw=os.getenv("AI_PROVIDER", "auto").strip(),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        webhook_base=(os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip(),
        port=int(os.getenv("PORT", "8080")),
    )
