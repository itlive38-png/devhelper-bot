"""Admin: dasturlash tillari, bo'limlar, maslahatlar va test savollarini boshqarish.

Matnlarni kiritishda Telegram'ning o'z formatlash vositalaridan foydalaning
(qalin, kursiv, `monospace`, kod bloki, havola) — ular avtomatik saqlanadi.
"""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.database import SECTIONS, Repos
from app.keyboards.admin import confirm_kb, lang_manage_kb, langs_kb, tips_admin_kb
from app.keyboards.callbacks import AdminCB
from app.keyboards.user import NOT_MENU, cancel_menu, main_menu
from app.middlewares import IsAdmin
from app.states import AdminStates
from app.utils.telegram import NO_PREVIEW, safe_edit
from app.utils.text import esc

router = Router(name="admin_content")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

MAX_SECTION_LEN = 3800

FORMAT_HINT = (
    "<i>💡 Telegram formatlashidan foydalaning: matnni belgilab → qalin, kursiv, monospace, "
    "havola. Kod uchun ``` bilan kod bloki yozing.</i>"
)

QUIZ_FORMAT = (
    "❓ <b>Yangi test savoli</b>\n\nQuyidagi formatda yuboring:\n\n"
    "<code>Savol matni?\n"
    "+ To'g'ri javob\n"
    "- Noto'g'ri javob 1\n"
    "- Noto'g'ri javob 2\n"
    "- Noto'g'ri javob 3\n"
    "? Izoh (ixtiyoriy)</code>\n\n"
    "Javoblar soni: 2–10 ta, faqat bittasi «+» bilan."
)


# ------------------------------------------------------------------ ro'yxat
async def _langs_view(repos: Repos):
    langs = await repos.languages.list(only_active=False)
    return f"📚 <b>Tillar</b> ({len(langs)} ta)\n\n🚫 — foydalanuvchilarga ko'rinmaydi", langs_kb(langs)


@router.callback_query(AdminCB.filter(F.action == "langs"))
async def cb_langs(callback: CallbackQuery, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    text, kb = await _langs_view(repos)
    await safe_edit(callback, text, kb)
    await callback.answer()


async def _lang_view(repos: Repos, lang_id: int):
    lang = await repos.languages.get(lang_id)
    if not lang:
        return None
    filled = []
    for key, title in SECTIONS.items():
        content = await repos.languages.get_section(lang_id, key)
        filled.append(f"{'✅' if content else '⬜'} {title}")
    tips = len(await repos.languages.tips(lang_id))
    quiz = await repos.languages.quiz_count(lang_id)
    status = "ko'rinadi" if lang["is_active"] else "yashirin"
    text = (
        f"{lang['emoji']} <b>{esc(lang['name'])}</b>  ({status})\n\n"
        + "\n".join(filled)
        + f"\n\n💡 Maslahatlar: {tips}  ·  ❓ Test savollari: {quiz}"
    )
    return text, lang_manage_kb(lang)


async def _send_lang_view(message: Message, repos: Repos, lang_id: int) -> None:
    view = await _lang_view(repos, lang_id)
    if view:
        await message.answer(view[0], reply_markup=view[1])


@router.callback_query(AdminCB.filter(F.action == "lang"))
async def cb_lang(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    view = await _lang_view(repos, callback_data.id)
    if not view:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    await safe_edit(callback, *view)
    await callback.answer()


# ------------------------------------------------------------------ yangi til / nom
def _parse_name(raw: str) -> tuple[str, str]:
    """'🐍 Python' -> ('🐍', 'Python'); 'Python' -> ('💻', 'Python')"""
    raw = raw.strip()
    first, _, rest = raw.partition(" ")
    if rest and not any(ch.isalnum() for ch in first):
        return first, rest.strip()
    return "💻", raw


@router.callback_query(AdminCB.filter(F.action.in_({"lang_new", "lang_rename"})))
async def cb_lang_name(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext) -> None:
    new = callback_data.action == "lang_new"
    await state.set_state(AdminStates.lang_new if new else AdminStates.lang_rename)
    await state.update_data(lang_id=callback_data.id)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            "🔤 Emoji va til nomini yuboring.\n<i>Masalan: 🦫 Elixir</i>", reply_markup=cancel_menu()
        )
    await callback.answer()


@router.message(AdminStates.lang_new, F.text, NOT_MENU)
async def lang_new(message: Message, state: FSMContext, repos: Repos) -> None:
    emoji, name = _parse_name(message.text)
    if not 1 <= len(name) <= 40:
        await message.answer("❗ Nom 1–40 belgi bo'lishi kerak.")
        return
    lang_id = await repos.languages.create(name, emoji)
    await state.clear()
    await message.answer(f"✅ {emoji} <b>{esc(name)}</b> qo'shildi. Endi bo'limlarini to'ldiring.",
                         reply_markup=main_menu(True))
    await _send_lang_view(message, repos, lang_id)


@router.message(AdminStates.lang_rename, F.text, NOT_MENU)
async def lang_rename(message: Message, state: FSMContext, repos: Repos) -> None:
    lang_id = (await state.get_data()).get("lang_id", 0)
    emoji, name = _parse_name(message.text)
    if not 1 <= len(name) <= 40:
        await message.answer("❗ Nom 1–40 belgi bo'lishi kerak.")
        return
    await repos.languages.update(lang_id, name=name, emoji=emoji)
    await state.clear()
    await message.answer("✅ Saqlandi.", reply_markup=main_menu(True))
    await _send_lang_view(message, repos, lang_id)


# ------------------------------------------------------------------ ko'rinish / tartib / o'chirish
@router.callback_query(AdminCB.filter(F.action == "lang_toggle"))
async def cb_lang_toggle(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    lang = await repos.languages.get(callback_data.id)
    if lang:
        await repos.languages.update(lang["id"], is_active=0 if lang["is_active"] else 1)
        view = await _lang_view(repos, lang["id"])
        await safe_edit(callback, *view)
    await callback.answer("✅ Saqlandi")


@router.callback_query(AdminCB.filter(F.action == "lang_up"))
async def cb_lang_up(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    moved = await repos.languages.move_up(callback_data.id)
    await callback.answer("⬆️ Ko'tarildi" if moved else "Allaqachon birinchi o'rinda")


@router.callback_query(AdminCB.filter(F.action == "lang_del"))
async def cb_lang_del(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    lang = await repos.languages.get(callback_data.id)
    if not lang:
        await callback.answer()
        return
    await safe_edit(
        callback,
        f"🗑 <b>{esc(lang['name'])}</b> va uning barcha bo'limlari, maslahatlari, test savollari "
        "butunlay o'chirilsinmi?\n\n<i>Bu amalni qaytarib bo'lmaydi. Vaqtincha yashirish uchun "
        "«🙈 Yashirish» tugmasidan foydalaning.</i>",
        confirm_kb(AdminCB(action="lang_del_ok", id=lang["id"]), AdminCB(action="lang", id=lang["id"])),
    )
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "lang_del_ok"))
async def cb_lang_del_ok(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    await repos.languages.delete(callback_data.id)
    text, kb = await _langs_view(repos)
    await safe_edit(callback, text, kb)
    await callback.answer("🗑 O'chirildi")


# ------------------------------------------------------------------ bo'limni tahrirlash
@router.callback_query(AdminCB.filter(F.action == "sec_edit"))
async def cb_section_edit(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext, repos: Repos) -> None:
    lang = await repos.languages.get(callback_data.id)
    section = callback_data.value
    if not lang or section not in SECTIONS:
        await callback.answer()
        return
    await state.set_state(AdminStates.lang_section)
    await state.update_data(lang_id=lang["id"], section=section)
    current = await repos.languages.get_section(lang["id"], section)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            f"✏️ <b>{esc(lang['name'])} — {SECTIONS[section]}</b>\n\n"
            "Hozirgi matn quyida. Uni nusxalab, tahrirlab, yangi matnni yuboring.\n" + FORMAT_HINT,
            reply_markup=cancel_menu(),
        )
        if current:
            await callback.message.answer(current, link_preview_options=NO_PREVIEW)
    await callback.answer()


@router.message(AdminStates.lang_section, F.text, NOT_MENU)
async def section_save(message: Message, state: FSMContext, repos: Repos, bot: Bot) -> None:
    data = await state.get_data()
    html = message.html_text
    if len(html) > MAX_SECTION_LEN:
        await message.answer(f"❗ Matn juda uzun ({len(html)} belgi, ruxsat: {MAX_SECTION_LEN}). Qisqartiring.")
        return
    # Saqlashdan oldin Telegram bu HTMLni qabul qilishini tekshiramiz
    try:
        preview = await message.answer(html, link_preview_options=NO_PREVIEW)
    except TelegramBadRequest as exc:
        await message.answer(f"❗ Formatlashda xato: {esc(str(exc))}")
        return
    await repos.languages.set_section(data["lang_id"], data["section"], html)
    await state.clear()
    await preview.reply("✅ Bo'lim saqlandi (yuqorida foydalanuvchilar ko'radigan ko'rinish).",
                        reply_markup=main_menu(True))
    await _send_lang_view(message, repos, data["lang_id"])


# ------------------------------------------------------------------ maslahatlar
@router.callback_query(AdminCB.filter(F.action == "tip_new"))
async def cb_tip_new(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext) -> None:
    await state.set_state(AdminStates.tip_new)
    await state.update_data(lang_id=callback_data.id)
    target = "umumiy maslahat (kunning maslahati uchun)" if not callback_data.id else "maslahat"
    if isinstance(callback.message, Message):
        await callback.message.answer(f"💡 Yangi {target} matnini yuboring.\n{FORMAT_HINT}",
                                      reply_markup=cancel_menu())
    await callback.answer()


@router.message(AdminStates.tip_new, F.text, NOT_MENU)
async def tip_save(message: Message, state: FSMContext, repos: Repos) -> None:
    lang_id = (await state.get_data()).get("lang_id") or None
    html = message.html_text
    if len(html) > 1500:
        await message.answer("❗ Maslahat 1500 belgidan oshmasin.")
        return
    await repos.languages.add_tip(lang_id, html)
    await state.clear()
    await message.answer("✅ Maslahat qo'shildi.", reply_markup=main_menu(True))
    if lang_id:
        await _send_lang_view(message, repos, lang_id)


@router.callback_query(AdminCB.filter(F.action == "tips"))
async def cb_tips(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    tips = await repos.languages.tips(callback_data.id)
    if not tips:
        await callback.answer("Maslahatlar yo'q.", show_alert=True)
        return
    body = "\n\n".join(f"<b>#{i}.</b> {t['text']}" for i, t in enumerate(tips, 1))
    text = f"🗂 <b>Maslahatlar</b>\n\n{body}\n\nO'chirish uchun raqamni bosing 👇"
    if len(text) > 4000:
        text = f"🗂 <b>Maslahatlar</b>: {len(tips)} ta (ro'yxat uzun).\n\nO'chirish uchun raqamni bosing 👇"
    await safe_edit(callback, text, tips_admin_kb(tips, callback_data.id))
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "tip_del"))
async def cb_tip_del(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    await repos.languages.delete_tip(callback_data.id)
    await callback.answer("🗑 O'chirildi")
    lang_id = int(callback_data.value or 0)
    tips = await repos.languages.tips(lang_id)
    if tips:
        await cb_tips(callback, AdminCB(action="tips", id=lang_id), repos)
    else:
        view = await _lang_view(repos, lang_id)
        if view:
            await safe_edit(callback, *view)


# ------------------------------------------------------------------ test savollari
def parse_quiz(text: str) -> tuple[str, list[str], int, str] | str:
    """Admin yuborgan matnni savolga aylantiradi yoki xato matnini qaytaradi."""
    question_lines, options, explanation, correct = [], [], "", -1
    for line in (l.strip() for l in text.strip().splitlines()):
        if not line:
            continue
        if line.startswith("+"):
            if correct != -1:
                return "Faqat bitta to'g'ri javob («+») bo'lishi kerak."
            correct = len(options)
            options.append(line[1:].strip())
        elif line.startswith("-"):
            options.append(line[1:].strip())
        elif line.startswith("?"):
            explanation = line[1:].strip()
        elif options:
            return f"Javoblardan keyin noma'lum qator: «{line[:40]}»"
        else:
            question_lines.append(line)
    question = " ".join(question_lines)
    if not question:
        return "Savol matni yo'q."
    if len(question) > 280:
        return "Savol 280 belgidan oshmasin."
    if not 2 <= len(options) <= 10:
        return "Javoblar soni 2 dan 10 gacha bo'lishi kerak."
    if correct == -1:
        return "To'g'ri javob «+» bilan belgilanmagan."
    if any(not o or len(o) > 100 for o in options):
        return "Har bir javob 1–100 belgi bo'lishi kerak."
    if len(explanation) > 200:
        return "Izoh 200 belgidan oshmasin."
    return question, options, correct, explanation


@router.callback_query(AdminCB.filter(F.action == "quiz_new"))
async def cb_quiz_new(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext) -> None:
    await state.set_state(AdminStates.quiz_new)
    await state.update_data(lang_id=callback_data.id)
    if isinstance(callback.message, Message):
        await callback.message.answer(QUIZ_FORMAT, reply_markup=cancel_menu())
    await callback.answer()


@router.message(AdminStates.quiz_new, F.text, NOT_MENU)
async def quiz_save(message: Message, state: FSMContext, repos: Repos) -> None:
    lang_id = (await state.get_data()).get("lang_id", 0)
    parsed = parse_quiz(message.text)
    if isinstance(parsed, str):
        await message.answer(f"❗ {parsed}\n\nQaytadan yuboring yoki ❌ Bekor qilish ni bosing.")
        return
    question, options, correct, explanation = parsed
    await repos.quiz.add_question(lang_id, question, options, correct, explanation)
    await message.answer(
        "✅ Savol qo'shildi. Yana savol yuborishingiz mumkin yoki ❌ Bekor qilish ni bosing."
    )
