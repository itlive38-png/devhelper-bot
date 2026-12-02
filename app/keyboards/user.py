"""Foydalanuvchi uchun tugmalar."""
from __future__ import annotations

from aiogram import F
from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database import SECTIONS
from app.services.pricing import BATTERY, BOX, CONDITIONS, REPAIRED

from .callbacks import AICB, LangCB, PhoneCB, QuizCB, SearchCB


class Btn:
    """Asosiy menyu tugmalari matni (bir joyda saqlanadi)."""

    LANGS = "📚 Dasturlash tillari"
    AI = "🤖 AI yordamchi"
    PHONE = "📱 Telefon narxi"
    QUIZ = "📝 Test"
    TIP = "💡 Kunning maslahati"
    SEARCH = "🔍 Qidiruv"
    TOP = "🏆 Reyting"
    HELP = "ℹ️ Yordam"
    ADMIN = "⚙️ Admin panel"

    AI_RESET = "🧹 Yangi suhbat"
    BACK = "⬅️ Bosh menyu"
    CANCEL = "❌ Bekor qilish"

    ALL_MENU = {LANGS, AI, PHONE, QUIZ, TIP, SEARCH, TOP, HELP, ADMIN, BACK, CANCEL}


def main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=Btn.LANGS), KeyboardButton(text=Btn.AI)],
        [KeyboardButton(text=Btn.PHONE), KeyboardButton(text=Btn.QUIZ)],
        [KeyboardButton(text=Btn.TIP), KeyboardButton(text=Btn.SEARCH)],
        [KeyboardButton(text=Btn.TOP), KeyboardButton(text=Btn.HELP)],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=Btn.ADMIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, input_field_placeholder="Bo'limni tanlang")


def ai_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=Btn.AI_RESET), KeyboardButton(text=Btn.BACK)]],
        resize_keyboard=True,
        input_field_placeholder="Savolingizni yozing...",
    )


def cancel_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=Btn.CANCEL)]], resize_keyboard=True)


# ------------------------------------------------------------ tillar
def languages_kb(languages: list[dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for lang in languages:
        kb.button(text=f"{lang['emoji']} {lang['name']}", callback_data=LangCB(action="open", lang_id=lang["id"]))
    kb.adjust(2)
    return kb.as_markup()


def language_kb(lang_id: int, has_tips: bool, has_quiz: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for key, title in SECTIONS.items():
        kb.button(text=title, callback_data=LangCB(action="sec", lang_id=lang_id, section=key))
    if has_tips:
        kb.button(text="💡 Maslahatlar", callback_data=LangCB(action="tips", lang_id=lang_id))
    if has_quiz:
        kb.button(text="📝 Shu til bo'yicha test", callback_data=QuizCB(action="play", lang_id=lang_id))
    kb.button(text="🤖 AI dan so'rash", callback_data=AICB(action="start"))
    kb.button(text="⬅️ Tillar ro'yxati", callback_data=LangCB(action="list"))
    kb.adjust(1, 2, 2, 1, 1, 1, 1)
    return kb.as_markup()


def section_back_kb(lang_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Orqaga", callback_data=LangCB(action="open", lang_id=lang_id))
    kb.button(text="📚 Barcha tillar", callback_data=LangCB(action="list"))
    return kb.as_markup()


def tips_kb(lang_id: int, page: int, total: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if total > 1:
        kb.button(text="◀️", callback_data=LangCB(action="tips", lang_id=lang_id, page=(page - 1) % total))
        kb.button(text=f"{page + 1}/{total}", callback_data=LangCB(action="tips", lang_id=lang_id, page=page))
        kb.button(text="▶️", callback_data=LangCB(action="tips", lang_id=lang_id, page=(page + 1) % total))
    kb.button(text="⬅️ Orqaga", callback_data=LangCB(action="open", lang_id=lang_id))
    if total > 1:
        kb.adjust(3, 1)
    else:
        kb.adjust(1)
    return kb.as_markup()


def search_results_kb(results: list[dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for r in results:
        title = SECTIONS.get(r["section"], r["section"])
        kb.button(text=f"{r['emoji']} {r['name']} — {title}",
                  callback_data=SearchCB(lang_id=r["language_id"], section=r["section"]))
    kb.adjust(1)
    return kb.as_markup()


# ------------------------------------------------------------ test
def quiz_menu_kb(languages: list[dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🎲 Aralash savollar", callback_data=QuizCB(action="play", lang_id=0))
    for lang in languages:
        kb.button(text=f"{lang['emoji']} {lang['name']} ({lang['cnt']})",
                  callback_data=QuizCB(action="play", lang_id=lang["id"]))
    kb.button(text="🏆 Reyting", callback_data=QuizCB(action="top"))
    full, rest = divmod(len(languages), 2)
    kb.adjust(1, *([2] * full), *([rest] if rest else []), 1)
    return kb.as_markup()


def quiz_next_kb(lang_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="➡️ Keyingi savol", callback_data=QuizCB(action="play", lang_id=lang_id))
    kb.button(text="📋 Test menyusi", callback_data=QuizCB(action="menu"))
    return kb.as_markup()


# ------------------------------------------------------------ AI
def ai_start_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🤖 AI bilan suhbatni boshlash", callback_data=AICB(action="start"))
    return kb.as_markup()


# ------------------------------------------------------------ telefon
PAGE_SIZE = 14


def brands_kb(brands: list[dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    visible = [b for b in brands if b["models_count"]]
    for b in visible:
        kb.button(text=b["name"], callback_data=PhoneCB(action="brand", id=b["id"]))
    kb.button(text="🔍 Model nomini yozib qidirish", callback_data=PhoneCB(action="search"))
    full, rest = divmod(len(visible), 3)
    kb.adjust(*([3] * full), *([rest] if rest else []), 1)
    return kb.as_markup()


def models_kb(models: list[dict], brand_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    visible = [m for m in models if m["variants_count"]]
    pages = max(1, (len(visible) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(page, pages - 1))
    chunk = visible[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]
    for m in chunk:
        kb.button(text=m["name"], callback_data=PhoneCB(action="model", id=m["id"]))
    sizes = [2] * ((len(chunk) + 1) // 2)
    if pages > 1:
        kb.button(text="◀️", callback_data=PhoneCB(action="brand", id=brand_id, page=(page - 1) % pages))
        kb.button(text=f"{page + 1}/{pages}", callback_data=PhoneCB(action="brand", id=brand_id, page=page))
        kb.button(text="▶️", callback_data=PhoneCB(action="brand", id=brand_id, page=(page + 1) % pages))
        sizes.append(3)
    kb.button(text="⬅️ Brendlar", callback_data=PhoneCB(action="brands"))
    sizes.append(1)
    kb.adjust(*sizes)
    return kb.as_markup()


def variants_kb(variants: list[dict], brand_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for v in variants:
        kb.button(text=f"💾 {v['storage']}", callback_data=PhoneCB(action="var", id=v["id"]))
    kb.button(text="⬅️ Modellar", callback_data=PhoneCB(action="brand", id=brand_id))
    full, rest = divmod(len(variants), 2)
    kb.adjust(*([2] * full), *([rest] if rest else []), 1)
    return kb.as_markup()


def _options_kb(action: str, options: dict[str, str], back: PhoneCB) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for key, title in options.items():
        kb.button(text=title, callback_data=PhoneCB(action=action, value=key))
    kb.button(text="⬅️ Orqaga", callback_data=back)
    kb.adjust(1)
    return kb.as_markup()


def condition_kb(model_id: int) -> InlineKeyboardMarkup:
    return _options_kb("cond", CONDITIONS, PhoneCB(action="model", id=model_id))


def battery_kb(variant_id: int) -> InlineKeyboardMarkup:
    return _options_kb("bat", BATTERY, PhoneCB(action="var", id=variant_id))


def box_kb() -> InlineKeyboardMarkup:
    return _options_kb("box", BOX, PhoneCB(action="back_bat"))


def repaired_kb() -> InlineKeyboardMarkup:
    return _options_kb("rep", REPAIRED, PhoneCB(action="back_box"))


def result_kb(variant_id: int, model_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🔁 Boshqa holat bilan hisoblash", callback_data=PhoneCB(action="var", id=variant_id))
    kb.button(text="💾 Boshqa xotira", callback_data=PhoneCB(action="model", id=model_id))
    kb.button(text="📱 Boshqa telefon", callback_data=PhoneCB(action="brands"))
    kb.button(text="📝 Haqiqiy narxni ulashish", callback_data=PhoneCB(action="report", id=variant_id))
    kb.adjust(1)
    return kb.as_markup()


def search_models_kb(models: list[dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for m in models:
        kb.button(text=f"{m['brand_name']} {m['name']}", callback_data=PhoneCB(action="model", id=m["id"]))
    kb.button(text="⬅️ Brendlar", callback_data=PhoneCB(action="brands"))
    kb.adjust(1)
    return kb.as_markup()


def subscribe_kb(channel: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📢 Kanalga o'tish", url=f"https://t.me/{channel.lstrip('@')}")
    kb.button(text="✅ Obuna bo'ldim", callback_data="sub:check")
    kb.adjust(1)
    return kb.as_markup()


# Holatdagi (FSM) matn handlerlari menyu tugmalarini "yutib" yubormasligi uchun filtr
NOT_MENU = F.func(lambda m: (getattr(m, "text", None) or "") not in Btn.ALL_MENU)
