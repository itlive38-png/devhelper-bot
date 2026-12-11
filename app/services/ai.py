"""Claude API bilan ishlash xizmati."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from app.config import Config

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """Sen "DevHelper" Telegram botidagi dasturlash bo'yicha yordamchisan.

Vazifang:
- Dasturlash, IT, kompyuter va texnologiyalarga oid savollarga javob berish: kod yozish, xatolarni topish, \
kodni tushuntirish, texnologiya tanlash, o'qish rejasi tuzish, intervyuga tayyorlanish.
- Telefonlar va gadjetlar haqida umumiy maslahat berish ham mumkin, lekin aniq bozor narxlarini aytma: \
buning uchun foydalanuvchini botdagi "📱 Telefon narxi" bo'limiga yo'naltir.

Qoidalar:
- Foydalanuvchi qaysi tilda yozsa, o'sha tilda javob ber. Odatiy til — o'zbek (lotin yozuvida).
- Javoblar aniq va amaliy bo'lsin. Kod misollarini ```til ... ``` bloklarida ber.
- Javobni ixcham saqla (odatda 2500 belgidan oshmasin). Foydalanuvchi so'rasa batafsil yoz.
- Agar savol mavzudan tashqari bo'lsa (masalan, siyosat, tibbiyot, uy vazifasi bo'lmagan boshqa fanlar), \
muloyimlik bilan bu bot dasturlash uchun ekanini ayt.
- Bilmagan narsangni o'ylab topma. Ishonching komil bo'lmasa, shuni ochiq ayt.
- Zararli dastur, xakerlik hujumi yoki boshqalarga zarar yetkazadigan kod yozma.
- Telegram Markdown'idan foydalan: **qalin**, `kod`, ro'yxatlar. Jadval chizma."""


class AIError(Exception):
    """Foydalanuvchiga ko'rsatiladigan xato. admin_alert=True bo'lsa adminga ham xabar beriladi."""

    def __init__(self, message: str, admin_alert: bool = False) -> None:
        super().__init__(message)
        self.admin_alert = admin_alert


@dataclass
class AIAnswer:
    text: str
    input_tokens: int
    output_tokens: int


# Asosiy model topilmasa (404) navbat bilan sinab ko'riladigan modellar
GEMINI_FALLBACK_MODELS = [
    "gemini-flash-latest",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
]
# Shu kodlarda keyingi modelga o'tiladi: topilmadi / limit tugadi / server band yoki xato
GEMINI_SWITCH_CODES = {404, 429, 500, 502, 503, 504}
GEMINI_RETRY_CODES = {500, 502, 503, 504}

TRUNCATED_NOTE = "\n\n…(javob uzun bo'lgani uchun qisqartirildi. \"Davom et\" deb yozing)"
EMPTY_ANSWER = "Javob bo'sh qaytdi, savolni boshqacha yozib ko'ring."


class AIService:
    """Ikki provayderni qo'llab-quvvatlaydi: Google Gemini (AI Studio) va Anthropic Claude."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.provider = config.ai_provider
        self._client = None
        self._gemini_models: list[str] = []
        if self.provider == "gemini":
            try:
                from google import genai
                from google.genai import types

                # SDK 3.x standart bo'yicha v1 ishlatadi; "-latest" nomlari faqat v1beta da bor
                self._client = genai.Client(
                    api_key=config.gemini_api_key,
                    http_options=types.HttpOptions(api_version="v1beta"),
                )
                self._gemini_models = [config.gemini_model] + [
                    m for m in GEMINI_FALLBACK_MODELS if m != config.gemini_model
                ]
            except ImportError:
                log.error("google-genai kutubxonasi o'rnatilmagan: pip install google-genai")
        elif self.provider == "anthropic":
            try:
                from anthropic import AsyncAnthropic

                self._client = AsyncAnthropic(api_key=config.anthropic_api_key, max_retries=2, timeout=90)
            except ImportError:
                log.error("anthropic kutubxonasi o'rnatilmagan: pip install anthropic")
        if self._client:
            log.info("AI provayder: %s, model: %s", self.provider, self.model)

    @property
    def available(self) -> bool:
        return self._client is not None

    @property
    def model(self) -> str:
        if self.provider == "gemini":
            return self._gemini_models[0] if self._gemini_models else self.config.gemini_model
        return self.config.ai_model

    async def ask(self, question: str, history: list[dict] | None = None) -> AIAnswer:
        if not self._client:
            raise AIError("AI xizmati sozlanmagan.")
        history = history or []
        if self.provider == "gemini":
            return await self._ask_gemini(question, history)
        return await self._ask_anthropic(question, history)

    # ------------------------------------------------------------------ Gemini
    async def _ask_gemini(self, question: str, history: list[dict]) -> AIAnswer:
        from google.genai import errors, types

        contents = [
            types.Content(role="model" if m["role"] == "assistant" else "user", parts=[types.Part(text=m["content"])])
            for m in history
        ]
        contents.append(types.Content(role="user", parts=[types.Part(text=question)]))

        # Flash modellar avval "o'ylaydi"; bu ham chiqish tokenlariga kiradi, shuning uchun zaxira qo'shamiz
        base_cfg = {
            "system_instruction": SYSTEM_PROMPT,
            "max_output_tokens": self.config.ai_max_tokens + 4000,
        }
        try:
            thinking = types.ThinkingConfig(thinking_level="low")
        except Exception:  # eski SDK yoki model qo'llamasa
            thinking = None

        async def call(model: str, with_thinking: bool):
            cfg = dict(base_cfg)
            if with_thinking and thinking is not None:
                cfg["thinking_config"] = thinking
            return await self._client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(**cfg),
            )

        async def call_model(model: str):
            try:
                return await call(model, with_thinking=True)
            except errors.APIError as exc:
                if getattr(exc, "code", 0) == 400 and "think" in str(exc).lower():
                    return await call(model, with_thinking=False)  # model thinking_level ni qo'llamaydi
                raise

        async def call_with_retry(model: str):
            """Server band bo'lsa (503) bir marta qisqa pauzadan keyin qayta uriniladi."""
            try:
                return await call_model(model)
            except errors.APIError as exc:
                if getattr(exc, "code", 0) not in GEMINI_RETRY_CODES:
                    raise
                log.warning("Gemini %s band (%s), 2 soniyadan keyin qayta urinish", model, exc.code)
                await asyncio.sleep(2)
                return await call_model(model)

        try:
            resp = None
            models = list(self._gemini_models)
            for i, model in enumerate(models):
                try:
                    # qisqa pauza bilan qayta urinish faqat asosiy modelda, qolganlari darhol sinaladi
                    resp = await (call_with_retry(model) if i == 0 else call_model(model))
                except errors.APIError as exc:
                    code = getattr(exc, "code", 0)
                    if code in GEMINI_SWITCH_CODES and i < len(models) - 1:
                        log.warning("Gemini %s ishlamadi (%s), keyingi model sinab ko'riladi", model, code)
                        if code == 404:  # mavjud bo'lmagan modelni boshqa sinamaymiz
                            self._gemini_models.remove(model)
                        continue
                    raise
                if i > 0:
                    log.info("Javob zaxira model orqali olindi: %s", model)
                break
        except errors.APIError as exc:
            code = getattr(exc, "code", 0) or 0
            log.error("Gemini API xatosi %s: %s", code, exc)
            text = str(exc).lower()
            if code == 429:
                raise AIError("Hozir so'rovlar juda ko'p. Bir daqiqadan keyin qayta urinib ko'ring.") from exc
            if code in GEMINI_RETRY_CODES:
                raise AIError("Google AI serverlari hozir band. Bir-ikki daqiqadan keyin qayta urinib ko'ring.") from exc
            if code in (401, 403) or "api key" in text or "api_key" in text:
                raise AIError("AI sozlamalarida muammo bor. Admin xabardor qilindi.", admin_alert=True) from exc
            if code == 404:
                raise AIError("AI modeli topilmadi. Admin xabardor qilindi.", admin_alert=True) from exc
            raise AIError("AI javob bera olmadi. Keyinroq urinib ko'ring.") from exc
        except Exception as exc:
            log.warning("Gemini ulanish xatosi: %s", exc)
            raise AIError("AI serveriga ulanib bo'lmadi. Birozdan keyin urinib ko'ring.") from exc

        try:
            text = (resp.text or "").strip()
        except Exception:  # javob xavfsizlik filtri tomonidan to'silgan bo'lishi mumkin
            text = ""
        finish = ""
        if getattr(resp, "candidates", None):
            finish = str(getattr(resp.candidates[0], "finish_reason", "") or "")
        if "MAX_TOKENS" in finish and text:
            text += TRUNCATED_NOTE
        if not text and "SAFETY" in finish:
            text = "Bu savolga javob bera olmayman. Iltimos, dasturlash bo'yicha savol bering."
        usage = getattr(resp, "usage_metadata", None)
        return AIAnswer(
            text=text or EMPTY_ANSWER,
            input_tokens=getattr(usage, "prompt_token_count", 0) or 0,
            output_tokens=getattr(usage, "candidates_token_count", 0) or 0,
        )

    # ------------------------------------------------------------------ Claude
    async def _ask_anthropic(self, question: str, history: list[dict]) -> AIAnswer:
        from anthropic import APIConnectionError, APIStatusError, RateLimitError

        messages = [{"role": m["role"], "content": m["content"]} for m in history]
        messages.append({"role": "user", "content": question})

        try:
            resp = await self._client.messages.create(
                model=self.config.ai_model,
                max_tokens=self.config.ai_max_tokens,
                system=SYSTEM_PROMPT,
                messages=messages,
            )
        except RateLimitError as exc:
            log.warning("AI rate limit: %s", exc)
            raise AIError("Hozir so'rovlar juda ko'p. Bir daqiqadan keyin qayta urinib ko'ring.") from exc
        except APIConnectionError as exc:
            log.warning("AI ulanish xatosi: %s", exc)
            raise AIError("AI serveriga ulanib bo'lmadi. Birozdan keyin urinib ko'ring.") from exc
        except APIStatusError as exc:
            log.error("AI API xatosi %s: %s", exc.status_code, exc)
            if exc.status_code in (401, 403):
                raise AIError("AI sozlamalarida muammo bor. Admin xabardor qilindi.", admin_alert=True) from exc
            if exc.status_code == 400 and "credit" in str(exc).lower():
                raise AIError("AI xizmati vaqtincha ishlamayapti. Admin xabardor qilindi.", admin_alert=True) from exc
            raise AIError("AI javob bera olmadi. Keyinroq urinib ko'ring.") from exc

        text = "".join(block.text for block in resp.content if getattr(block, "type", "") == "text").strip()
        if resp.stop_reason == "max_tokens":
            text += TRUNCATED_NOTE
        return AIAnswer(
            text=text or EMPTY_ANSWER,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
        )
