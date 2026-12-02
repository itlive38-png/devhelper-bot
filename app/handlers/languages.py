"""Dasturlash tillari, maslahatlar va qidiruv bo'limlari."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.database import SECTIONS, Repos
from app.keyboards.callbacks import LangCB, SearchCB
from app.keyboards.user import (
    NOT_MENU,
    Btn,
    cancel_menu,
    language_kb,
    languages_kb,
    main_menu,
    search_results_kb,
    section_back_kb,
    tips_kb,
)
from app.states import SearchStates
from app.utils.telegram import NO_PREVIEW, safe_edit
from app.utils.text import esc, first_paragraph

router = Router(name="languages")

LIST_TEXT = "📚 <b>Dasturlash tillari</b>\n\nQaysi til haqida bilmoqchisiz?"


# ---------------------------------------------------------------- ro'yxat
@router.message(Command("languages"))
@router.message(F.text == Btn.LANGS)
async def show_languages(message: Message, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    languages = await repos.languages.list()
    if not languages:
        await message.answer("Hozircha tillar qo'shilmagan.")
        return
    await message.answer(LIST_TEXT, reply_markup=languages_kb(languages))


@router.callback_query(LangCB.filter(F.action == "list"))
async def cb_languages(callback: CallbackQuery, repos: Repos) -> None:
    await safe_edit(callback, LIST_TEXT, languages_kb(await repos.languages.list()))
    await callback.answer()


# ---------------------------------------------------------------- bitta til
async def _language_card(repos: Repos, lang_id: int) -> tuple[str, object] | None:
    lang = await repos.languages.get(lang_id)
    if not lang or not lang["is_active"]:
        return None
    about = await repos.languages.get_section(lang_id, "about") or ""
    has_tips = bool(await repos.languages.tips(lang_id))
    has_quiz = await repos.languages.quiz_count(lang_id) > 0
    preview = first_paragraph(about) if about else ""
    text = f"{lang['emoji']} <b>{esc(lang['name'])}</b>\n\n{preview}\n\n👇 Bo'limni tanlang:"
    return text, language_kb(lang_id, has_tips, has_quiz)


@router.callback_query(LangCB.filter(F.action == "open"))
async def cb_language(callback: CallbackQuery, callback_data: LangCB, repos: Repos) -> None:
    card = await _language_card(repos, callback_data.lang_id)
    if not card:
        await callback.answer("Bu til topilmadi yoki o'chirilgan.", show_alert=True)
        return
    await repos.stats.log(callback.from_user.id, "lang_view", callback_data.lang_id)
    text, kb = card
    await safe_edit(callback, text, kb)
    await callback.answer()


async def _section_text(repos: Repos, lang_id: int, section: str) -> str | None:
    lang = await repos.languages.get(lang_id)
    if not lang:
        return None
    content = await repos.languages.get_section(lang_id, section)
    title = SECTIONS.get(section, section)
    body = content or "<i>Bu bo'lim hali to'ldirilmagan.</i>"
    return f"{lang['emoji']} <b>{esc(lang['name'])}</b> — {title}\n\n{body}"


@router.callback_query(LangCB.filter(F.action == "sec"))
async def cb_section(callback: CallbackQuery, callback_data: LangCB, repos: Repos) -> None:
    text = await _section_text(repos, callback_data.lang_id, callback_data.section)
    if text is None:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    await safe_edit(callback, text, section_back_kb(callback_data.lang_id))
    await callback.answer()


@router.callback_query(LangCB.filter(F.action == "tips"))
async def cb_tips(callback: CallbackQuery, callback_data: LangCB, repos: Repos) -> None:
    lang = await repos.languages.get(callback_data.lang_id)
    tips = await repos.languages.tips(callback_data.lang_id)
    if not lang or not tips:
        await callback.answer("Maslahatlar hali yo'q.", show_alert=True)
        return
    page = callback_data.page % len(tips)
    text = f"{lang['emoji']} <b>{esc(lang['name'])}</b> — 💡 Maslahat #{page + 1}\n\n{tips[page]['text']}"
    await safe_edit(callback, text, tips_kb(lang["id"], page, len(tips)))
    await callback.answer()


# ---------------------------------------------------------------- kunning maslahati
@router.message(Command("tip"))
@router.message(F.text == Btn.TIP)
async def tip_of_day(message: Message, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    tip = await repos.languages.tip_of_the_day()
    if not tip:
        await message.answer("Maslahatlar hali qo'shilmagan.")
        return
    tag = f"{tip['emoji']} {esc(tip['language_name'])}" if tip.get("language_name") else "🧠 Umumiy"
    await message.answer(f"💡 <b>Kunning maslahati</b>  ·  {tag}\n\n{tip['text']}")


# ---------------------------------------------------------------- qidiruv
@router.message(Command("search"))
@router.message(F.text == Btn.SEARCH)
async def search_start(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchStates.query)
    await message.answer(
        "🔍 Nimani qidiramiz? So'z yoki ibora yozing.\n\n"
        "<i>Masalan: async, Django, pointer, Flexbox</i>",
        reply_markup=cancel_menu(),
    )


@router.message(SearchStates.query, F.text, NOT_MENU)
async def search_run(message: Message, state: FSMContext, repos: Repos, is_admin: bool) -> None:
    query = message.text.strip()
    if len(query) < 2:
        await message.answer("Kamida 2 ta belgi yozing.")
        return
    results = await repos.languages.search(query)
    await state.clear()
    if not results:
        await message.answer(
            f"😕 «{esc(query)}» bo'yicha hech narsa topilmadi.\n\n"
            "💡 Bu savolni 🤖 AI yordamchidan so'rab ko'ring.",
            reply_markup=main_menu(is_admin),
        )
        return
    await message.answer(
        f"🔍 «{esc(query)}» bo'yicha {len(results)} ta natija:", reply_markup=main_menu(is_admin)
    )
    await message.answer("Kerakli bo'limni tanlang 👇", reply_markup=search_results_kb(results))


@router.callback_query(SearchCB.filter())
async def cb_search_result(callback: CallbackQuery, callback_data: SearchCB, repos: Repos) -> None:
    text = await _section_text(repos, callback_data.lang_id, callback_data.section)
    if text is None:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    if isinstance(callback.message, Message):
        await callback.message.answer(
            text, reply_markup=section_back_kb(callback_data.lang_id), link_preview_options=NO_PREVIEW
        )
    await callback.answer()
