"""AI yordamchi (Claude) bilan suhbat."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.chat_action import ChatActionSender

from app.config import Config
from app.database import Repos
from app.keyboards.callbacks import AICB
from app.keyboards.user import NOT_MENU, Btn, ai_menu
from app.services.ai import AIError, AIService
from app.states import AIStates
from app.utils.markdown import md_to_tg_messages
from app.utils.telegram import answer_html_or_plain

router = Router(name="ai")
log = logging.getLogger(__name__)

MAX_QUESTION_LEN = 4000
_busy: set[int] = set()  # bir foydalanuvchi bir vaqtda faqat bitta savol beradi


async def _limit_for(repos: Repos, db_user: dict, is_admin: bool) -> int | None:
    if is_admin:
        return None  # admin uchun cheklov yo'q
    key = "ai_premium_limit" if db_user.get("is_premium") else "ai_daily_limit"
    return await repos.settings.get_int(key)


async def _enter_ai(message: Message, state: FSMContext, repos: Repos, ai: AIService,
                    user_id: int, db_user: dict, is_admin: bool) -> None:
    if not ai.available or not await repos.settings.get_bool("ai_enabled"):
        await message.answer("🤖 AI yordamchi hozircha o'chirilgan. Keyinroq urinib ko'ring.")
        return
    await state.set_state(AIStates.chat)
    limit = await _limit_for(repos, db_user, is_admin)
    used = await repos.ai.used_today(user_id)
    limit_text = "cheklanmagan" if limit is None else f"{max(0, limit - used)} / {limit}"
    await message.answer(
        "🤖 <b>AI yordamchi</b>\n\n"
        "Dasturlash bo'yicha istalgan savolingizni yozing. Masalan:\n"
        "• <i>Python'da list va tuple farqi nima?</i>\n"
        "• <i>Bu kodda qanday xato bor?</i> (kodni yuboring)\n"
        "• <i>Backend dasturchi bo'lish uchun 6 oylik reja tuzib ber</i>\n\n"
        f"📊 Bugungi savollar: <b>{limit_text}</b>\n"
        f"🧠 Men oxirgi xabarlarimizni eslab qolaman. Yangi mavzu uchun «{Btn.AI_RESET}» ni bosing.",
        reply_markup=ai_menu(),
    )


@router.message(Command("ai"))
@router.message(F.text == Btn.AI)
async def ai_start(message: Message, state: FSMContext, repos: Repos, ai: AIService,
                   db_user: dict, is_admin: bool) -> None:
    await _enter_ai(message, state, repos, ai, message.from_user.id, db_user, is_admin)


@router.callback_query(AICB.filter(F.action == "start"))
async def cb_ai_start(callback: CallbackQuery, state: FSMContext, repos: Repos, ai: AIService,
                      db_user: dict, is_admin: bool) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        await _enter_ai(callback.message, state, repos, ai, callback.from_user.id, db_user, is_admin)


@router.message(AIStates.chat, F.text == Btn.AI_RESET)
async def ai_reset(message: Message, repos: Repos) -> None:
    await repos.ai.clear_history(message.from_user.id)
    await message.answer("🧹 Suhbat tozalandi. Yangi savol berishingiz mumkin.")


@router.message(AIStates.chat, F.text, NOT_MENU)
async def ai_question(message: Message, bot: Bot, repos: Repos, ai: AIService, config: Config,
                      db_user: dict, is_admin: bool) -> None:
    user_id = message.from_user.id
    question = message.text.strip()

    if not await repos.settings.get_bool("ai_enabled") or not ai.available:
        await message.answer("🤖 AI yordamchi hozir o'chirilgan.")
        return
    if len(question) > MAX_QUESTION_LEN:
        await message.answer(f"✂️ Savol juda uzun ({len(question)} belgi). Iltimos, {MAX_QUESTION_LEN} belgigacha qisqartiring.")
        return
    if user_id in _busy:
        await message.answer("⏳ Oldingi savolingizga javob tayyorlanmoqda, biroz kuting.")
        return

    limit = await _limit_for(repos, db_user, is_admin)
    used = await repos.ai.used_today(user_id)
    if limit is not None and used >= limit:
        await message.answer(
            f"📊 Bugungi limit tugadi ({limit} ta savol). Ertaga yana savol berishingiz mumkin.\n\n"
            "Ungacha 📚 Dasturlash tillari va 🔍 Qidiruv bo'limlaridan foydalaning."
        )
        return

    _busy.add(user_id)
    try:
        history = await repos.ai.history(user_id, config.ai_history_size)
        async with ChatActionSender.typing(bot=bot, chat_id=message.chat.id):
            answer = await ai.ask(question, history)
    except AIError as exc:
        await message.answer(f"⚠️ {exc}")
        if exc.admin_alert:
            asyncio.create_task(_alert_admins(bot, config, repos, f"AI xatosi: {exc.details}"))
        return
    except Exception:
        log.exception("AI kutilmagan xato")
        await message.answer("⚠️ Kutilmagan xato yuz berdi. Birozdan keyin qayta urinib ko'ring.")
        return
    finally:
        _busy.discard(user_id)

    await repos.ai.increment(user_id)
    await repos.ai.add_exchange(user_id, question, answer.text)
    await repos.stats.log(user_id, "ai_question", answer.output_tokens)

    parts = md_to_tg_messages(answer.text)
    for part in parts:
        await answer_html_or_plain(message, part)

    if limit is not None:
        left = limit - used - 1
        if left in (3, 1, 0):
            await message.answer(f"ℹ️ Bugun yana <b>{left}</b> ta savol berishingiz mumkin.")


@router.message(AIStates.chat, ~F.text)
async def ai_non_text(message: Message) -> None:
    await message.answer("📝 Hozircha faqat matnli savollarni qabul qilaman. Kodni matn sifatida yuboring.")


_last_alert = {"t": 0.0}


async def _alert_admins(bot: Bot, config: Config, repos: Repos, text: str) -> None:
    loop = asyncio.get_running_loop()
    if loop.time() - _last_alert["t"] < 1800:  # 30 daqiqada bir martadan ko'p emas
        return
    _last_alert["t"] = loop.time()
    for admin_id in set(config.admin_ids) | set(await repos.users.admin_ids()):
        try:
            await bot.send_message(admin_id, f"🚨 {text}", parse_mode=None)
        except Exception:
            pass

