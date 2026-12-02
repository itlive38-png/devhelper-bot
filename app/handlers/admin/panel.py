"""Admin panel: menyu, statistika, xabar yuborish, foydalanuvchilar, sozlamalar, narx xabarlari."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.config import Config
from app.database import Repos
from app.keyboards.admin import admin_menu, back_kb, confirm_kb, report_kb, settings_kb, user_card_kb
from app.keyboards.callbacks import AdminCB
from app.keyboards.user import NOT_MENU, Btn, cancel_menu, main_menu
from app.middlewares import IsAdmin
from app.services.currency import fetch_usd_rate
from app.services.pricing import CONDITIONS
from app.states import AdminStates
from app.utils.telegram import safe_edit
from app.utils.text import esc, format_sum, user_link

router = Router(name="admin_panel")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())
log = logging.getLogger(__name__)


# =================================================================== menyu
async def _menu_text(repos: Repos) -> str:
    users = await repos.users.count()
    return (
        "⚙️ <b>Admin panel</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{format_sum(users)}</b>\n"
        "Kerakli bo'limni tanlang 👇"
    )


@router.message(Command("admin"))
@router.message(F.text == Btn.ADMIN)
async def admin_start(message: Message, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    await message.answer(await _menu_text(repos), reply_markup=admin_menu(await repos.phones.pending_count()))


@router.callback_query(AdminCB.filter(F.action == "menu"))
async def cb_menu(callback: CallbackQuery, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    await safe_edit(callback, await _menu_text(repos), admin_menu(await repos.phones.pending_count()))
    await callback.answer()


# =================================================================== statistika
@router.callback_query(AdminCB.filter(F.action == "stats"))
async def cb_stats(callback: CallbackQuery, repos: Repos) -> None:
    s = await repos.stats.overview()
    phones = await repos.phones.counts()
    langs = await repos.stats.top_languages()
    top_phones = await repos.stats.top_phones()

    lines = [
        "📊 <b>Statistika</b>\n",
        "<b>👥 Foydalanuvchilar</b>",
        f"Jami: <b>{format_sum(s['users_total'])}</b>",
        f"Bugun qo'shildi: {s['users_today']}  ·  7 kunda: {s['users_week']}",
        f"Bugun faol: {s['active_today']}  ·  7 kunda faol: {s['active_week']}",
        f"Bloklangan: {s['banned']}  ·  Premium: {s['premium']}",
        "",
        "<b>🤖 AI</b>",
        f"Bugun savollar: {s['ai_today']}  ·  Jami: {format_sum(s['ai_total'])}",
        "",
        "<b>📱 Telefon narxi</b>",
        f"Bugun hisoblashlar: {s['price_today']}  ·  Jami: {format_sum(s['price_total'])}",
        f"Bazada: {phones['brands']} brend, {phones['models']} model, {phones['variants']} variant",
        "",
        f"<b>📝 Testlar:</b> jami {format_sum(s['quiz_total'])} ta javob",
    ]
    if langs:
        lines += ["", "<b>🔥 Eng ko'p ko'rilgan tillar</b>"]
        lines += [f"{l['emoji']} {esc(l['name'])} — {l['cnt']}" for l in langs]
    if top_phones:
        lines += ["", "<b>📱 Eng ko'p tekshirilgan telefonlar</b>"]
        lines += [f"• {esc(p['brand'])} {esc(p['model'])} — {p['cnt']}" for p in top_phones]
    await safe_edit(callback, "\n".join(lines), back_kb())
    await callback.answer()


# =================================================================== xabar yuborish
@router.callback_query(AdminCB.filter(F.action == "bc"))
async def cb_broadcast(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.broadcast)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            "📢 Barcha foydalanuvchilarga yuboriladigan xabarni jo'nating.\n\n"
            "Matn, rasm, video, fayl — istalgan turdagi xabar bo'lishi mumkin. "
            "Formatlash va tugmalar saqlanadi.",
            reply_markup=cancel_menu(),
        )
    await callback.answer()


@router.message(AdminStates.broadcast, NOT_MENU)
async def broadcast_preview(message: Message, state: FSMContext, repos: Repos) -> None:
    await state.update_data(bc_chat=message.chat.id, bc_msg=message.message_id)
    count = len(await repos.users.all_active_ids())
    await message.answer(
        f"👆 Shu xabar <b>{format_sum(count)}</b> ta foydalanuvchiga yuborilsinmi?",
        reply_markup=confirm_kb(AdminCB(action="bc_go"), AdminCB(action="menu")),
    )


@router.callback_query(AdminCB.filter(F.action == "bc_go"))
async def cb_broadcast_go(callback: CallbackQuery, state: FSMContext, bot: Bot, repos: Repos) -> None:
    data = await state.get_data()
    await state.clear()
    if "bc_msg" not in data:
        await callback.answer("Xabar topilmadi, qaytadan boshlang.", show_alert=True)
        return
    await safe_edit(callback, "🚀 Yuborish boshlandi. Tugagach hisobot yuboraman.")
    await callback.answer()
    if isinstance(callback.message, Message):
        await callback.message.answer("Bosh menyu:", reply_markup=main_menu(True))
    asyncio.create_task(_run_broadcast(bot, repos, callback.from_user.id, data["bc_chat"], data["bc_msg"]))


async def _run_broadcast(bot: Bot, repos: Repos, admin_id: int, from_chat: int, msg_id: int) -> None:
    ids = await repos.users.all_active_ids()
    ok = blocked = failed = 0
    for i, uid in enumerate(ids, 1):
        try:
            await bot.copy_message(uid, from_chat, msg_id)
            ok += 1
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after + 1)
            try:
                await bot.copy_message(uid, from_chat, msg_id)
                ok += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            blocked += 1
        except Exception as exc:
            log.debug("Broadcast %s: %s", uid, exc)
            failed += 1
        if i % 25 == 0:
            await asyncio.sleep(1)  # Telegram limiti: ~30 xabar/soniya
    await bot.send_message(
        admin_id,
        "📢 <b>Xabar yuborish yakunlandi</b>\n\n"
        f"✅ Yetkazildi: {format_sum(ok)}\n"
        f"🚫 Botni bloklagan: {format_sum(blocked)}\n"
        f"⚠️ Xato: {format_sum(failed)}",
    )


# =================================================================== foydalanuvchilar
@router.callback_query(AdminCB.filter(F.action == "users"))
async def cb_users(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.user_lookup)
    await safe_edit(
        callback,
        "👤 <b>Foydalanuvchilar</b>\n\nFoydalanuvchining ID raqamini yoki @username ini yuboring.\n"
        "<i>Foydalanuvchi xabarini shu yerga forward qilsangiz ham bo'ladi (agar u ruxsat bergan bo'lsa).</i>",
        back_kb(),
    )
    await callback.answer()


async def _user_card(repos: Repos, user: dict) -> str:
    score = await repos.quiz.score(user["id"])
    used = await repos.ai.used_today(user["id"])
    flags = []
    if user["is_admin"]:
        flags.append("👑 admin")
    if user["is_premium"]:
        flags.append("⭐ premium")
    if user["is_banned"]:
        flags.append("⛔ bloklangan")
    return (
        f"👤 {user_link(user['id'], user['full_name'])}\n"
        f"🆔 <code>{user['id']}</code>\n"
        f"🔗 {('@' + esc(user['username'])) if user['username'] else '—'}\n"
        f"📅 Qo'shilgan: {user['created_at'][:16]}\n"
        f"🕐 Oxirgi faollik: {user['last_seen'][:16]}\n"
        f"🤖 Bugun AI savollari: {used}\n"
        f"📝 Test: {score['correct']}/{score['total']}\n"
        f"🏷 Holat: {', '.join(flags) or 'oddiy'}"
    )


@router.message(AdminStates.user_lookup, NOT_MENU)
async def user_lookup(message: Message, state: FSMContext, repos: Repos, config: Config) -> None:
    user = None
    if message.forward_origin and getattr(message.forward_origin, "sender_user", None):
        user = await repos.users.get(message.forward_origin.sender_user.id)
    elif message.text:
        user = await repos.users.find(message.text)
    if not user:
        await message.answer("😕 Foydalanuvchi topilmadi. ID yoki @username ni tekshiring.")
        return
    await state.clear()
    can_admins = message.from_user.id in config.admin_ids
    await message.answer(await _user_card(repos, user), reply_markup=user_card_kb(user, can_admins))


@router.callback_query(AdminCB.filter(F.action == "u_flag"))
async def cb_user_flag(callback: CallbackQuery, callback_data: AdminCB, repos: Repos, config: Config) -> None:
    flag = callback_data.value
    if flag == "is_admin" and callback.from_user.id not in config.admin_ids:
        await callback.answer("Faqat asosiy admin boshqa adminlarni tayinlay oladi.", show_alert=True)
        return
    if flag in {"is_banned", "is_admin"} and callback_data.id in config.admin_ids:
        await callback.answer("Asosiy adminni o'zgartirib bo'lmaydi.", show_alert=True)
        return
    user = await repos.users.get(callback_data.id)
    if not user:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    await repos.users.set_flag(user["id"], flag, not user[flag])
    user = await repos.users.get(user["id"])
    await safe_edit(callback, await _user_card(repos, user),
                    user_card_kb(user, callback.from_user.id in config.admin_ids))
    await callback.answer("✅ Saqlandi")


@router.callback_query(AdminCB.filter(F.action == "u_aiclear"))
async def cb_user_aiclear(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    await repos.ai.clear_history(callback_data.id)
    await callback.answer("🧹 AI tarixi tozalandi", show_alert=True)


# =================================================================== sozlamalar
SETTING_RULES: dict[str, tuple[str, str]] = {
    # kalit: (savol matni, turi)
    "ai_daily_limit": ("Oddiy foydalanuvchi uchun kunlik AI savollar soni (0 = AI faqat premiumlar uchun):", "int"),
    "ai_premium_limit": ("Premium foydalanuvchi uchun kunlik AI savollar soni:", "int"),
    "usd_rate": ("1 dollar necha so'm? (masalan 12850.5)\n<i>Qo'lda kiritilsa avto yangilash o'chiriladi.</i>", "float"),
    "price_spread": ("Narx oralig'i foizda (masalan 6 → ±6%):", "percent"),
    "required_channel": ("Majburiy obuna kanali (masalan @mening_kanalim). O'chirish uchun «-» yuboring.\n"
                         "<i>Bot kanalda admin bo'lishi shart!</i>", "channel"),
}


async def _settings_text_kb(repos: Repos):
    keys = ["ai_enabled", "ai_daily_limit", "ai_premium_limit", "usd_rate", "usd_rate_auto",
            "price_spread", "required_channel", "usd_rate_updated"]
    s = {k: await repos.settings.get(k) for k in keys}
    updated = s["usd_rate_updated"] or "—"
    text = (
        "⚙️ <b>Sozlamalar</b>\n\n"
        f"💵 Kurs oxirgi marta avtomatik yangilangan: {updated}\n\n"
        "O'zgartirish uchun tugmani bosing 👇"
    )
    return text, settings_kb(s)


@router.callback_query(AdminCB.filter(F.action == "settings"))
async def cb_settings(callback: CallbackQuery, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    text, kb = await _settings_text_kb(repos)
    await safe_edit(callback, text, kb)
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "toggle"))
async def cb_toggle(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    key = callback_data.value
    if key not in {"ai_enabled", "usd_rate_auto"}:
        await callback.answer()
        return
    await repos.settings.set(key, "0" if await repos.settings.get_bool(key) else "1")
    text, kb = await _settings_text_kb(repos)
    await safe_edit(callback, text, kb)
    await callback.answer("✅ Saqlandi")


@router.callback_query(AdminCB.filter(F.action == "rate_now"))
async def cb_rate_now(callback: CallbackQuery, repos: Repos) -> None:
    rate = await fetch_usd_rate()
    if not rate:
        await callback.answer("❌ cbu.uz dan kursni olib bo'lmadi. Keyinroq urinib ko'ring.", show_alert=True)
        return
    from datetime import datetime

    await repos.settings.set("usd_rate", f"{rate:.2f}")
    await repos.settings.set("usd_rate_updated", datetime.now().strftime("%d.%m.%Y %H:%M"))
    text, kb = await _settings_text_kb(repos)
    await safe_edit(callback, text, kb)
    await callback.answer(f"✅ 1$ = {rate:,.2f} so'm".replace(",", " "), show_alert=True)


@router.callback_query(AdminCB.filter(F.action == "set"))
async def cb_set(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext) -> None:
    rule = SETTING_RULES.get(callback_data.value)
    if not rule:
        await callback.answer()
        return
    await state.set_state(AdminStates.setting_value)
    await state.update_data(setting_key=callback_data.value)
    if isinstance(callback.message, Message):
        await callback.message.answer(f"✏️ {rule[0]}", reply_markup=cancel_menu())
    await callback.answer()


@router.message(AdminStates.setting_value, F.text, NOT_MENU)
async def setting_value(message: Message, state: FSMContext, repos: Repos, bot: Bot) -> None:
    key = (await state.get_data()).get("setting_key", "")
    rule = SETTING_RULES.get(key)
    if not rule:
        await state.clear()
        return
    raw = message.text.strip().replace(" ", "").replace(",", ".")
    kind = rule[1]
    try:
        if kind == "int":
            value = int(raw)
            if not 0 <= value <= 10_000:
                raise ValueError
        elif kind == "float":
            value = float(raw)
            if value <= 0:
                raise ValueError
            await repos.settings.set("usd_rate_auto", "0")
        elif kind == "percent":
            pct = float(raw.rstrip("%"))
            if not 0 <= pct <= 50:
                raise ValueError
            value = round(pct / 100, 4)
        elif kind == "channel":
            if raw == "-":
                value = ""
            else:
                value = raw if raw.startswith("@") else "@" + raw.split("/")[-1]
                try:
                    me = await bot.get_me()
                    member = await bot.get_chat_member(value, me.id)
                    if member.status not in {"administrator", "creator"}:
                        await message.answer("❗ Bot bu kanalda admin emas. Avval botni kanalga admin qiling.")
                        return
                except Exception:
                    await message.answer("❗ Kanal topilmadi yoki bot unga qo'shilmagan.")
                    return
        else:
            raise ValueError
    except ValueError:
        await message.answer("❗ Noto'g'ri qiymat. Qaytadan kiriting.")
        return
    await repos.settings.set(key, value)
    await state.clear()
    await message.answer("✅ Saqlandi.", reply_markup=main_menu(True))
    text, kb = await _settings_text_kb(repos)
    await message.answer(text, reply_markup=kb)


# =================================================================== narx xabarlari
async def _show_next_report(callback: CallbackQuery, repos: Repos) -> None:
    reports = await repos.phones.pending_reports(1)
    if not reports:
        await safe_edit(callback, "✅ Tekshirilmagan narx xabarlari yo'q.", back_kb())
        return
    r = reports[0]
    diff = (r["price"] / r["base_price"] - 1) * 100 if r["base_price"] else 0
    total = await repos.phones.pending_count()
    text = (
        f"📝 <b>Narx xabari</b> (navbatda: {total})\n\n"
        f"📱 {esc(r['brand_name'])} {esc(r['model_name'])} · {esc(r['storage'])}\n"
        f"Holati: {CONDITIONS.get(r['condition'], r['condition'])}\n"
        f"💰 Aytilgan narx: <b>{format_sum(r['price'])} so'm</b>\n"
        f"📊 Bazadagi ideal narx: {format_sum(r['base_price'])} so'm ({diff:+.0f}%)\n"
        f"👤 {user_link(r['user_id'], str(r['user_id']))} · {r['created_at'][:16]}"
    )
    await safe_edit(callback, text, report_kb(r["id"]))


@router.callback_query(AdminCB.filter(F.action == "reports"))
async def cb_reports(callback: CallbackQuery, repos: Repos) -> None:
    await _show_next_report(callback, repos)
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action.in_({"rep_ok", "rep_no"})))
async def cb_report_decide(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    status = "approved" if callback_data.action == "rep_ok" else "rejected"
    await repos.phones.set_report_status(callback_data.id, status)
    await callback.answer("✅ Tasdiqlandi" if status == "approved" else "❌ Rad etildi")
    await _show_next_report(callback, repos)
