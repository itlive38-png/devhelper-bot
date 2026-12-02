"""Middleware'lar: foydalanuvchini ro'yxatga olish, bloklash, spamdan himoya, majburiy obuna."""
from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Filter
from aiogram.types import CallbackQuery, Message, TelegramObject, Update, User

from app.config import Config
from app.database import Repos
from app.keyboards.user import subscribe_kb

log = logging.getLogger(__name__)
Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]


class UserMiddleware(BaseMiddleware):
    """Har bir so'rovda foydalanuvchini bazaga yozadi va `db_user`, `is_admin` ni uzatadi."""

    def __init__(self, repos: Repos, config: Config) -> None:
        self.repos = repos
        self.config = config
        self._last_upsert: dict[int, float] = {}

    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        user: User | None = data.get("event_from_user")
        if user is None or user.is_bot:
            return await handler(event, data)

        # Har bir xabarda bazaga yozmaslik uchun: 60 soniyada bir marta yangilaymiz
        now = time.monotonic()
        if now - self._last_upsert.get(user.id, 0) > 60:
            is_new = await self.repos.users.upsert(user.id, user.full_name, user.username)
            self._last_upsert[user.id] = now
            if is_new:
                data["is_new_user"] = True
                if user.id in self.config.admin_ids:
                    await self.repos.users.set_flag(user.id, "is_admin", True)

        db_user = await self.repos.users.get(user.id) or {}
        data["db_user"] = db_user
        data["is_admin"] = user.id in self.config.admin_ids or bool(db_user.get("is_admin"))

        if db_user.get("is_banned") and not data["is_admin"]:
            if isinstance(event, Update) and event.message:
                await event.message.answer("⛔ Siz botdan foydalanishdan cheklangansiz.")
            elif isinstance(event, Update) and event.callback_query:
                await event.callback_query.answer("⛔ Siz cheklangansiz.", show_alert=True)
            return None
        return await handler(event, data)


class ThrottlingMiddleware(BaseMiddleware):
    """Juda tez yuborilgan xabarlarni e'tiborsiz qoldiradi (spamdan himoya)."""

    def __init__(self, rate: float = 0.6) -> None:
        self.rate = rate
        self._last: dict[int, float] = {}
        self._warned: dict[int, float] = {}

    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        user: User | None = data.get("event_from_user")
        if user is None or data.get("is_admin"):
            return await handler(event, data)
        now = time.monotonic()
        if now - self._last.get(user.id, 0) < self.rate:
            if isinstance(event, Message) and now - self._warned.get(user.id, 0) > 10:
                self._warned[user.id] = now
                await event.answer("⏳ Iltimos, sekinroq yozing.")
            return None
        self._last[user.id] = now
        if len(self._last) > 50_000:  # xotira to'lib ketmasligi uchun
            self._last.clear()
            self._warned.clear()
        return await handler(event, data)


class SubscriptionMiddleware(BaseMiddleware):
    """Agar admin majburiy kanal belgilagan bo'lsa, obunani tekshiradi."""

    CACHE_TTL = 600

    def __init__(self, repos: Repos) -> None:
        self.repos = repos
        self._ok: dict[int, float] = {}

    async def is_subscribed(self, bot: Bot, channel: str, user_id: int) -> bool:
        if time.monotonic() - self._ok.get(user_id, 0) < self.CACHE_TTL:
            return True
        try:
            member = await bot.get_chat_member(channel, user_id)
        except TelegramAPIError as exc:
            # Bot kanalda admin bo'lmasa tekshirib bo'lmaydi — foydalanuvchini to'smaymiz
            log.warning("Obunani tekshirib bo'lmadi (%s): %s", channel, exc)
            return True
        ok = member.status in {"creator", "administrator", "member", "restricted"}
        if ok:
            self._ok[user_id] = time.monotonic()
        return ok

    async def __call__(self, handler: Handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        channel = (await self.repos.settings.get("required_channel")).strip()
        user: User | None = data.get("event_from_user")
        if not channel or user is None or data.get("is_admin"):
            return await handler(event, data)
        if not isinstance(event, (Message, CallbackQuery)):
            return await handler(event, data)

        bot: Bot = data["bot"]
        if await self.is_subscribed(bot, channel, user.id):
            if isinstance(event, CallbackQuery) and event.data == "sub:check":
                await event.answer("✅ Rahmat! Endi botdan foydalanishingiz mumkin.", show_alert=True)
                if event.message:
                    await event.message.delete()
                return None
            return await handler(event, data)

        text = (
            "📢 Botdan foydalanish uchun kanalimizga obuna bo'ling, "
            "so'ng <b>✅ Obuna bo'ldim</b> tugmasini bosing."
        )
        if isinstance(event, CallbackQuery):
            await event.answer("❗ Avval kanalga obuna bo'ling.", show_alert=True)
        else:
            await event.answer(text, reply_markup=subscribe_kb(channel))
        return None


class IsAdmin(Filter):
    async def __call__(self, event: TelegramObject, is_admin: bool = False) -> bool:
        return is_admin
