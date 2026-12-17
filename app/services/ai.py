"""AI yordamchi xizmati.

Bir nechta provayderni qo'llab-quvvatlaydi va ularni navbat bilan sinaydi:
Google Gemini -> Groq -> OpenRouter -> Anthropic Claude (qaysilarining kaliti berilgan bo'lsa).
Bittasi band bo'lsa yoki limiti tugasa, avtomatik keyingisiga o'tiladi.
"""
from __future__ import annotations

import asyncio
import logging

import aiohttp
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

    def __init__(self, message: str, admin_alert: bool = False, details: str = "") -> None:
        super().__init__(message)
        self.admin_alert = admin_alert
        self.details = details or message


@dataclass
class AIAnswer:
    text: str
    input_tokens: int
    output_tokens: int


GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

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
    """AI provayderlarini boshqaradi va zaxira tartibida chaqiradi."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self._gemini = None
        self._anthropic = None
        self._gemini_models: list[str] = []
        self.providers: list[str] = []

        for name in config.ai_providers:
            if name == "gemini":
                try:
                    from google import genai
                    from google.genai import types

                    # SDK 3.x standart bo'yicha v1 ishlatadi; "-latest" nomlari faqat v1beta da bor
                    self._gemini = genai.Client(
                        api_key=config.gemini_api_key,
                        http_options=types.HttpOptions(api_version="v1beta"),
                    )
                    self._gemini_models = [config.gemini_model] + [
                        m for m in GEMINI_FALLBACK_MODELS if m != config.gemini_model
                    ]
                except ImportError:
                    log.error("google-genai kutubxonasi o'rnatilmagan: pip install google-genai")
                    continue
            elif name == "anthropic":
                try:
                    from anthropic import AsyncAnthropic

                    self._anthropic = AsyncAnthropic(api_key=config.anthropic_api_key, max_retries=2, timeout=90)
                except ImportError:
                    log.error("anthropic kutubxonasi o'rnatilmagan: pip install anthropic")
                    continue
            self.providers.append(name)

        if self.providers:
            log.info("AI provayderlar (navbat bilan): %s", " -> ".join(self.providers))

    @property
    def available(self) -> bool:
        return bool(self.providers)

    @property
    def provider(self) -> str:
        return self.providers[0] if self.providers else ""

    async def ask(self, question: str, history: list[dict] | None = None) -> AIAnswer:
        if not self.providers:
            raise AIError("AI xizmati sozlanmagan.")
        history = history or []
        errors_seen: list[AIError] = []
        for name in self.providers:
            try:
                if name == "gemini":
                    answer = await self._ask_gemini(question, history)
                elif name == "anthropic":
                    answer = await self._ask_anthropic(question, history)
                elif name == "groq":
                    answer = await self._ask_openai_compat(
                        "Groq", GROQ_URL, self.config.groq_api_key, self.config.groq_model, question, history
                    )
                else:  # openrouter
                    answer = await self._ask_openai_compat(
                        "OpenRouter", OPENROUTER_URL, self.config.openrouter_api_key,
                        self.config.openrouter_model, question, history,
                    )
            except AIError as exc:
                exc.details = f"{name}: {exc}"
                errors_seen.append(exc)
                if len(errors_seen) < len(self.providers):
                    log.warning("AI provayder %s ishlamadi (%s), keyingisiga o'tiladi", name, exc)
                continue
            if errors_seen:
                log.info("Javob zaxira provayder orqali olindi: %s", name)
            return answer

        # Hammasi ishlamadi: oxirgi xato, lekin admin ogohlantirishi saqlanadi
        last = errors_seen[-1]
        raise AIError(
            str(last),
            admin_alert=any(e.admin_alert for e in errors_seen),
            details="; ".join(e.details for e in errors_seen),
        )

    # ------------------------------------------------------------------ Groq / OpenRouter
    async def _ask_openai_compat(
        self, label: str, url: str, api_key: str, model: str, question: str, history: list[dict]
    ) -> AIAnswer:
        """OpenAI bilan mos API (Groq, OpenRouter) orqali so'rov."""
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages += [{"role": m["role"], "content": m["content"]} for m in history]
        messages.append({"role": "user", "content": question})
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        if label == "OpenRouter":
            headers["X-Title"] = "DevHelper Telegram Bot"
        payload = {"model": model, "messages": messages, "max_tokens": self.config.ai_max_tokens + 2000}

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90)) as session:
                async with session.post(url, json=payload, headers=headers) as resp:
                    status = resp.status
                    data = await resp.json(content_type=None)
        except Exception as exc:
            log.warning("%s ulanish xatosi: %s", label, exc)
            raise AIError("AI serveriga ulanib bo'lmadi. Birozdan keyin urinib ko'ring.") from exc

        if status != 200 or not isinstance(data, dict) or "choices" not in data:
            detail = data.get("error") if isinstance(data, dict) else data
            log.error("%s API xatosi %s: %s", label, status, detail)
            if status in (401, 403):
                raise AIError("AI sozlamalarida muammo bor. Admin xabardor qilindi.", admin_alert=True)
            if status == 429:
                raise AIError("Hozir so'rovlar juda ko'p. Bir daqiqadan keyin qayta urinib ko'ring.")
            if status in (500, 502, 503, 504):
                raise AIError("AI serverlari hozir band. Bir-ikki daqiqadan keyin qayta urinib ko'ring.")
            raise AIError("AI javob bera olmadi. Keyinroq urinib ko'ring.")

        choice = (data.get("choices") or [{}])[0]
        text = ((choice.get("message") or {}).get("content") or "").strip()
        if choice.get("finish_reason") == "length" and text:
            text += TRUNCATED_NOTE
        usage = data.get("usage") or {}
        return AIAnswer(
            text=text or EMPTY_ANSWER,
            input_tokens=int(usage.get("prompt_tokens") or 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
        )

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
            return await self._gemini.aio.models.generate_content(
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
            resp = await self._anthropic.messages.create(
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
