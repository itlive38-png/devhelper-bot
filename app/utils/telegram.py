"""Telegram bilan ishlashdagi umumiy yordamchilar."""
from __future__ import annotations

import html as _html
import logging
import re

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, LinkPreviewOptions, Message

log = logging.getLogger(__name__)
NO_PREVIEW = LinkPreviewOptions(is_disabled=True)


async def safe_edit(
    callback: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    """Xabarni tahrirlaydi, iloji bo'lmasa yangi xabar yuboradi."""
    msg = callback.message
    if not isinstance(msg, Message):
        return
    try:
        if msg.text is not None:
            await msg.edit_text(text, reply_markup=reply_markup, link_preview_options=NO_PREVIEW)
            return
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc):
            return
        log.debug("Tahrirlab bo'lmadi: %s", exc)
    await msg.answer(text, reply_markup=reply_markup, link_preview_options=NO_PREVIEW)


async def answer_html_or_plain(message: Message, html: str, plain: str | None = None, **kwargs) -> Message:
    """HTML xato bo'lsa (masalan AI noto'g'ri belgi qaytarsa), oddiy matn sifatida yuboradi."""
    if plain is None:
        plain = _html.unescape(re.sub(r"<[^>]+>", "", html))
    try:
        return await message.answer(html, link_preview_options=NO_PREVIEW, **kwargs)
    except TelegramBadRequest as exc:
        log.warning("HTML yuborilmadi, oddiy matnga o'tildi: %s", exc)
        return await message.answer(plain[:4096], parse_mode=None, link_preview_options=NO_PREVIEW, **kwargs)
