"""Testlar (Telegram quiz so'rovnomasi orqali) va reyting."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, PollAnswer

from app.database import Repos
from app.keyboards.callbacks import QuizCB
from app.keyboards.user import Btn, quiz_menu_kb, quiz_next_kb
from app.utils.telegram import safe_edit
from app.utils.text import esc

router = Router(name="quiz")

MEDALS = ["🥇", "🥈", "🥉"]


async def _menu_text(repos: Repos, user_id: int) -> str:
    score = await repos.quiz.score(user_id)
    rank = await repos.quiz.rank(user_id)
    stat = (
        f"Sizning natijangiz: <b>{score['correct']}</b> / {score['total']} to'g'ri"
        + (f"  ·  reytingda <b>#{rank}</b>" if rank else "")
        if score["total"] else "Siz hali test yechmagansiz."
    )
    return f"📝 <b>Bilimingizni sinab ko'ring</b>\n\n{stat}\n\nYo'nalishni tanlang 👇"


@router.message(Command("quiz"))
@router.message(F.text == Btn.QUIZ)
async def quiz_menu(message: Message, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    langs = await repos.quiz.count_by_language()
    if not langs:
        await message.answer("Hozircha test savollari qo'shilmagan.")
        return
    await message.answer(await _menu_text(repos, message.from_user.id), reply_markup=quiz_menu_kb(langs))


@router.callback_query(QuizCB.filter(F.action == "menu"))
async def cb_quiz_menu(callback: CallbackQuery, repos: Repos) -> None:
    langs = await repos.quiz.count_by_language()
    await safe_edit(callback, await _menu_text(repos, callback.from_user.id), quiz_menu_kb(langs))
    await callback.answer()


@router.callback_query(QuizCB.filter(F.action == "play"))
async def cb_quiz_play(callback: CallbackQuery, callback_data: QuizCB, repos: Repos, bot: Bot) -> None:
    lang_id = callback_data.lang_id or None
    q = await repos.quiz.random_question(lang_id)
    if not q:
        await callback.answer("Bu yo'nalishda savol yo'q.", show_alert=True)
        return
    lang = await repos.languages.get(q["language_id"])
    prefix = f"[{lang['name']}] " if lang and not lang_id else ""
    poll = await bot.send_poll(
        chat_id=callback.from_user.id,
        question=(prefix + q["question"])[:300],
        options=[o[:100] for o in q["options"]],
        type="quiz",
        correct_option_id=q["correct"],
        explanation=(q["explanation"] or None) and q["explanation"][:200],
        is_anonymous=False,
        reply_markup=quiz_next_kb(callback_data.lang_id),
    )
    if poll.poll:
        await repos.quiz.save_poll(poll.poll.id, callback.from_user.id, q["id"], q["correct"])
    await repos.stats.log(callback.from_user.id, "quiz", q["id"])
    await callback.answer()


@router.poll_answer()
async def on_poll_answer(poll_answer: PollAnswer, repos: Repos) -> None:
    if not poll_answer.user:
        return
    record = await repos.quiz.pop_poll(poll_answer.poll_id)
    if not record or record["user_id"] != poll_answer.user.id:
        return
    is_correct = bool(poll_answer.option_ids) and poll_answer.option_ids[0] == record["correct"]
    await repos.quiz.record_answer(poll_answer.user.id, is_correct)


async def _leaderboard_text(repos: Repos, user_id: int) -> str:
    top = await repos.quiz.leaderboard(10)
    if not top:
        return "🏆 Reyting hali bo'sh. Birinchi bo'ling!"
    lines = ["🏆 <b>Eng yaxshi natijalar</b>\n"]
    for i, row in enumerate(top):
        place = MEDALS[i] if i < 3 else f"{i + 1}."
        name = esc(row["full_name"] or (row["username"] and "@" + row["username"]) or "Foydalanuvchi")
        acc = round(row["correct"] * 100 / row["total"]) if row["total"] else 0
        me = " ← siz" if row["user_id"] == user_id else ""
        lines.append(f"{place} {name} — <b>{row['correct']}</b> ball ({acc}%){me}")
    rank = await repos.quiz.rank(user_id)
    if rank and rank > 10:
        score = await repos.quiz.score(user_id)
        lines.append(f"\n…\n#{rank} Siz — <b>{score['correct']}</b> ball")
    return "\n".join(lines)


@router.message(Command("top"))
@router.message(F.text == Btn.TOP)
async def leaderboard(message: Message, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    await message.answer(await _leaderboard_text(repos, message.from_user.id))


@router.callback_query(QuizCB.filter(F.action == "top"))
async def cb_leaderboard(callback: CallbackQuery, repos: Repos) -> None:
    if isinstance(callback.message, Message):
        await callback.message.answer(await _leaderboard_text(repos, callback.from_user.id))
    await callback.answer()
