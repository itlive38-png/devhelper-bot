"""Claude API bilan ishlash xizmati."""
from __future__ import annotations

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


class AIService:
    def __init__(self, config: Config) -> None:
        self.config = config
        self._client = None
        if config.ai_available:
            try:
                from anthropic import AsyncAnthropic

                self._client = AsyncAnthropic(api_key=config.anthropic_api_key, max_retries=2, timeout=90)
            except ImportError:
                log.error("anthropic kutubxonasi o'rnatilmagan: pip install anthropic")

    @property
    def available(self) -> bool:
        return self._client is not None

    async def ask(self, question: str, history: list[dict] | None = None) -> AIAnswer:
        if not self._client:
            raise AIError("AI xizmati sozlanmagan.")

        from anthropic import APIConnectionError, APIStatusError, RateLimitError

        messages = [{"role": m["role"], "content": m["content"]} for m in (history or [])]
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
            text += "\n\n…(javob uzun bo'lgani uchun qisqartirildi. \"Davom et\" deb yozing)"
        return AIAnswer(
            text=text or "Javob bo'sh qaytdi, savolni boshqacha yozib ko'ring.",
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
        )
