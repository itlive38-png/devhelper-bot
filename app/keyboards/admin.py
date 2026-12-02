"""Admin panel tugmalari."""
from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database import SECTIONS

from .callbacks import AdminCB

PAGE = 12


def _back(kb: InlineKeyboardBuilder, action: str = "menu", text: str = "⬅️ Orqaga", **kw) -> None:
    kb.button(text=text, callback_data=AdminCB(action=action, **kw))


def admin_menu(pending_reports: int = 0) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📊 Statistika", callback_data=AdminCB(action="stats"))
    kb.button(text="📢 Xabar yuborish", callback_data=AdminCB(action="bc"))
    kb.button(text="📚 Tillar", callback_data=AdminCB(action="langs"))
    kb.button(text="📱 Telefonlar", callback_data=AdminCB(action="phones"))
    kb.button(text="👤 Foydalanuvchilar", callback_data=AdminCB(action="users"))
    kb.button(text="⚙️ Sozlamalar", callback_data=AdminCB(action="settings"))
    badge = f" ({pending_reports})" if pending_reports else ""
    kb.button(text=f"📝 Narx xabarlari{badge}", callback_data=AdminCB(action="reports"))
    kb.adjust(2, 2, 2, 1)
    return kb.as_markup()


def back_kb(action: str = "menu", **kw) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    _back(kb, action, **kw)
    return kb.as_markup()


def confirm_kb(yes: AdminCB, no: AdminCB) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Ha", callback_data=yes)
    kb.button(text="❌ Yo'q", callback_data=no)
    kb.adjust(2)
    return kb.as_markup()


# ------------------------------------------------------------ tillar
def langs_kb(languages: list[dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for lang in languages:
        mark = "" if lang["is_active"] else " 🚫"
        kb.button(text=f"{lang['emoji']} {lang['name']}{mark}", callback_data=AdminCB(action="lang", id=lang["id"]))
    kb.button(text="➕ Yangi til", callback_data=AdminCB(action="lang_new"))
    kb.button(text="💡 Umumiy maslahat qo'shish", callback_data=AdminCB(action="tip_new", id=0))
    _back(kb)
    full, rest = divmod(len(languages), 2)
    kb.adjust(*([2] * full), *([rest] if rest else []), 1, 1, 1)
    return kb.as_markup()


def lang_manage_kb(lang: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    lid = lang["id"]
    for key, title in SECTIONS.items():
        kb.button(text=f"✏️ {title}", callback_data=AdminCB(action="sec_edit", id=lid, value=key))
    kb.button(text="💡 Maslahat qo'shish", callback_data=AdminCB(action="tip_new", id=lid))
    kb.button(text="🗂 Maslahatlar", callback_data=AdminCB(action="tips", id=lid))
    kb.button(text="❓ Test savoli qo'shish", callback_data=AdminCB(action="quiz_new", id=lid))
    kb.button(text="🔤 Nomi / emoji", callback_data=AdminCB(action="lang_rename", id=lid))
    toggle = "🙈 Yashirish" if lang["is_active"] else "👁 Ko'rsatish"
    kb.button(text=toggle, callback_data=AdminCB(action="lang_toggle", id=lid))
    kb.button(text="⬆️ Yuqoriga", callback_data=AdminCB(action="lang_up", id=lid))
    kb.button(text="🗑 O'chirish", callback_data=AdminCB(action="lang_del", id=lid))
    _back(kb, "langs")
    kb.adjust(1, 2, 2, 2, 1, 2, 2, 1)
    return kb.as_markup()


def tips_admin_kb(tips: list[dict], lang_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for i, tip in enumerate(tips, 1):
        kb.button(text=f"🗑 #{i}", callback_data=AdminCB(action="tip_del", id=tip["id"], value=str(lang_id)))
    _back(kb, "lang", id=lang_id)
    full, rest = divmod(len(tips), 4)
    kb.adjust(*([4] * full), *([rest] if rest else []), 1)
    return kb.as_markup()


# ------------------------------------------------------------ telefonlar
def phones_menu_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📥 Excel yuklab olish", callback_data=AdminCB(action="xl_export"))
    kb.button(text="📤 Excel yuklash (import)", callback_data=AdminCB(action="xl_import"))
    kb.button(text="➕ Qo'lda qo'shish", callback_data=AdminCB(action="ph_add"))
    kb.button(text="✏️ Narxni tahrirlash", callback_data=AdminCB(action="pb"))
    kb.button(text="🧮 Koeffitsiyentlar", callback_data=AdminCB(action="factors"))
    _back(kb)
    kb.adjust(2, 1, 1, 1, 1)
    return kb.as_markup()


def admin_brands_kb(brands: list[dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for b in brands:
        kb.button(text=f"{b['name']} ({b['models_count']})", callback_data=AdminCB(action="pm", id=b["id"]))
    _back(kb, "phones")
    full, rest = divmod(len(brands), 3)
    kb.adjust(*([3] * full), *([rest] if rest else []), 1)
    return kb.as_markup()


def admin_models_kb(models: list[dict], brand_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    pages = max(1, (len(models) + PAGE - 1) // PAGE)
    page = max(0, min(page, pages - 1))
    chunk = models[page * PAGE:(page + 1) * PAGE]
    for m in chunk:
        kb.button(text=m["name"], callback_data=AdminCB(action="pmod", id=m["id"]))
    sizes = [2] * (len(chunk) // 2) + ([1] if len(chunk) % 2 else [])
    if pages > 1:
        kb.button(text="◀️", callback_data=AdminCB(action="pm", id=brand_id, page=(page - 1) % pages))
        kb.button(text=f"{page + 1}/{pages}", callback_data=AdminCB(action="pm", id=brand_id, page=page))
        kb.button(text="▶️", callback_data=AdminCB(action="pm", id=brand_id, page=(page + 1) % pages))
        sizes.append(3)
    kb.button(text="🗑 Brendni o'chirish", callback_data=AdminCB(action="brand_del", id=brand_id))
    _back(kb, "pb")
    sizes += [1, 1]
    kb.adjust(*sizes)
    return kb.as_markup()


def admin_variants_kb(variants: list[dict], model: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for v in variants:
        kb.button(text=f"✏️ {v['storage']}", callback_data=AdminCB(action="pvar", id=v["id"]))
        kb.button(text="🗑", callback_data=AdminCB(action="var_del", id=v["id"]))
    kb.button(text="🗑 Modelni o'chirish", callback_data=AdminCB(action="model_del", id=model["id"]))
    _back(kb, "pm", id=model["brand_id"])
    kb.adjust(*([2] * len(variants)), 1, 1)
    return kb.as_markup()


def factors_kb(factors: dict[str, dict[str, float]], labels: dict[str, tuple[str, dict[str, str]]]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for group, values in factors.items():
        group_title, options = labels[group]
        for key, value in values.items():
            title = options.get(key, key)
            kb.button(text=f"{group_title}: {title} — ×{value:g}",
                      callback_data=AdminCB(action="factor", value=f"{group}.{key}"))
    _back(kb, "phones")
    kb.adjust(1)
    return kb.as_markup()


def report_kb(report_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Tasdiqlash", callback_data=AdminCB(action="rep_ok", id=report_id))
    kb.button(text="❌ Rad etish", callback_data=AdminCB(action="rep_no", id=report_id))
    _back(kb)
    kb.adjust(2, 1)
    return kb.as_markup()


# ------------------------------------------------------------ sozlamalar
def settings_kb(s: dict[str, str]) -> InlineKeyboardMarkup:
    on = lambda key: "✅" if s.get(key) == "1" else "⛔"  # noqa: E731
    kb = InlineKeyboardBuilder()
    kb.button(text=f"🤖 AI yordamchi: {on('ai_enabled')}", callback_data=AdminCB(action="toggle", value="ai_enabled"))
    kb.button(text=f"📊 Kunlik AI limit: {s['ai_daily_limit']}", callback_data=AdminCB(action="set", value="ai_daily_limit"))
    kb.button(text=f"⭐ Premium AI limit: {s['ai_premium_limit']}", callback_data=AdminCB(action="set", value="ai_premium_limit"))
    kb.button(text=f"💵 Dollar kursi: {s['usd_rate']}", callback_data=AdminCB(action="set", value="usd_rate"))
    kb.button(text=f"🔄 Kursni avto yangilash: {on('usd_rate_auto')}", callback_data=AdminCB(action="toggle", value="usd_rate_auto"))
    kb.button(text="🔄 Kursni hozir yangilash", callback_data=AdminCB(action="rate_now"))
    spread = round(float(s.get("price_spread") or 0) * 100)
    kb.button(text=f"📏 Narx oralig'i: ±{spread}%", callback_data=AdminCB(action="set", value="price_spread"))
    channel = s.get("required_channel") or "yo'q"
    kb.button(text=f"📢 Majburiy kanal: {channel}", callback_data=AdminCB(action="set", value="required_channel"))
    _back(kb)
    kb.adjust(1)
    return kb.as_markup()


# ------------------------------------------------------------ foydalanuvchilar
def user_card_kb(user: dict, can_manage_admins: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    uid = user["id"]
    kb.button(text="✅ Blokdan chiqarish" if user["is_banned"] else "⛔ Bloklash",
              callback_data=AdminCB(action="u_flag", id=uid, value="is_banned"))
    kb.button(text="⭐ Premiumni olish" if user["is_premium"] else "⭐ Premium berish",
              callback_data=AdminCB(action="u_flag", id=uid, value="is_premium"))
    if can_manage_admins:
        kb.button(text="👑 Adminlikdan olish" if user["is_admin"] else "👑 Admin qilish",
                  callback_data=AdminCB(action="u_flag", id=uid, value="is_admin"))
    kb.button(text="🧹 AI tarixini tozalash", callback_data=AdminCB(action="u_aiclear", id=uid))
    _back(kb, "users")
    kb.adjust(1)
    return kb.as_markup()
