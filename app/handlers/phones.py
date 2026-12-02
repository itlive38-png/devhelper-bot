"""📱 Telefon narxini baholash bo'limi.

Jarayon: brend → model → xotira → holat → batareya → komplekt → ta'mir → natija.
"Yangi" holat tanlansa, qolgan savollar o'tkazib yuboriladi.
"""
from __future__ import annotations

from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.database import Repos
from app.keyboards.callbacks import PhoneCB
from app.keyboards.user import (
    NOT_MENU,
    Btn,
    battery_kb,
    box_kb,
    brands_kb,
    cancel_menu,
    condition_kb,
    main_menu,
    models_kb,
    repaired_kb,
    result_kb,
    search_models_kb,
    variants_kb,
)
from app.services.pricing import BATTERY, BOX, CONDITIONS, REPAIRED, PriceAnswers, estimate
from app.states import PhoneStates
from app.utils.telegram import safe_edit
from app.utils.text import esc, format_sum, parse_price_with_currency

router = Router(name="phones")

BRANDS_TEXT = "📱 <b>Telefon narxini aniqlash</b>\n\nBrendni tanlang yoki model nomini yozib qidiring 👇"
MAX_REPORTS_PER_DAY = 5


def _title(v: dict) -> str:
    year = f" ({v['release_year']})" if v.get("release_year") else ""
    return f"📱 <b>{esc(v['brand_name'])} {esc(v['model_name'])}</b> · {esc(v['storage'])}{year}"


def _plain_label(options: dict[str, str], key: str) -> str:
    """'👍 Yaxshi (mayda izlar)' -> 'Yaxshi (mayda izlar)'"""
    label = options.get(key, key)
    return label.split(" ", 1)[1] if " " in label else label


async def _get_wizard(state: FSMContext) -> dict:
    return (await state.get_data()).get("pw", {})


async def _set_wizard(state: FSMContext, **values) -> dict:
    pw = await _get_wizard(state)
    pw.update(values)
    await state.update_data(pw=pw)
    return pw


# ------------------------------------------------------------------ kirish
@router.message(Command("phone"))
@router.message(F.text == Btn.PHONE)
async def phone_start(message: Message, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    brands = await repos.phones.brands()
    if not brands:
        await message.answer("Hozircha telefonlar bazasi bo'sh.")
        return
    await message.answer(BRANDS_TEXT, reply_markup=brands_kb(brands))


@router.callback_query(PhoneCB.filter(F.action == "brands"))
async def cb_brands(callback: CallbackQuery, repos: Repos) -> None:
    await safe_edit(callback, BRANDS_TEXT, brands_kb(await repos.phones.brands()))
    await callback.answer()


@router.callback_query(PhoneCB.filter(F.action == "brand"))
async def cb_brand(callback: CallbackQuery, callback_data: PhoneCB, repos: Repos) -> None:
    brand = await repos.phones.brand(callback_data.id)
    if not brand:
        await callback.answer("Brend topilmadi.", show_alert=True)
        return
    models = await repos.phones.models(brand["id"])
    await safe_edit(
        callback,
        f"📱 <b>{esc(brand['name'])}</b>\n\nModelni tanlang 👇",
        models_kb(models, brand["id"], callback_data.page),
    )
    await callback.answer()


@router.callback_query(PhoneCB.filter(F.action == "model"))
async def cb_model(callback: CallbackQuery, callback_data: PhoneCB, state: FSMContext, repos: Repos) -> None:
    model = await repos.phones.model(callback_data.id)
    variants = await repos.phones.variants(callback_data.id) if model else []
    if not model or not variants:
        await callback.answer("Bu model uchun narx hali kiritilmagan.", show_alert=True)
        return
    await _set_wizard(state, model_id=model["id"])
    await safe_edit(
        callback,
        f"📱 <b>{esc(model['brand_name'])} {esc(model['name'])}</b>\n\nXotira hajmini tanlang 👇",
        variants_kb(variants, model["brand_id"]),
    )
    await callback.answer()


# ------------------------------------------------------------------ savollar
@router.callback_query(PhoneCB.filter(F.action == "var"))
async def cb_variant(callback: CallbackQuery, callback_data: PhoneCB, state: FSMContext, repos: Repos) -> None:
    v = await repos.phones.variant(callback_data.id)
    if not v:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    await _set_wizard(state, variant_id=v["id"], model_id=v["model_id"])
    await safe_edit(
        callback,
        f"{_title(v)}\n\n<b>1/4.</b> Telefonning tashqi holati qanday?",
        condition_kb(v["model_id"]),
    )
    await callback.answer()


@router.callback_query(PhoneCB.filter(F.action == "cond"))
async def cb_condition(callback: CallbackQuery, callback_data: PhoneCB, state: FSMContext, repos: Repos) -> None:
    if callback_data.value not in CONDITIONS:
        await callback.answer()
        return
    pw = await _set_wizard(state, condition=callback_data.value)
    if callback_data.value == "new":
        await _show_result(callback, state, repos, PriceAnswers.new_device())
        return
    v = await repos.phones.variant(pw.get("variant_id", 0))
    if not v:
        await callback.answer("Jarayon eskirgan, qaytadan boshlang.", show_alert=True)
        return
    await safe_edit(callback, f"{_title(v)}\n\n<b>2/4.</b> Batareya holati qanday?", battery_kb(v["id"]))
    await callback.answer()


@router.callback_query(PhoneCB.filter(F.action.in_({"bat", "back_bat"})))
async def cb_battery(callback: CallbackQuery, callback_data: PhoneCB, state: FSMContext, repos: Repos) -> None:
    pw = await _get_wizard(state)
    if callback_data.action == "back_bat":
        v = await repos.phones.variant(pw.get("variant_id", 0))
        if v:
            await safe_edit(callback, f"{_title(v)}\n\n<b>2/4.</b> Batareya holati qanday?", battery_kb(v["id"]))
        await callback.answer()
        return
    if callback_data.value not in BATTERY:
        await callback.answer()
        return
    pw = await _set_wizard(state, battery=callback_data.value)
    v = await repos.phones.variant(pw.get("variant_id", 0))
    if not v:
        await callback.answer("Jarayon eskirgan, qaytadan boshlang.", show_alert=True)
        return
    await safe_edit(callback, f"{_title(v)}\n\n<b>3/4.</b> Qutisi va hujjatlari bormi?", box_kb())
    await callback.answer()


@router.callback_query(PhoneCB.filter(F.action.in_({"box", "back_box"})))
async def cb_box(callback: CallbackQuery, callback_data: PhoneCB, state: FSMContext, repos: Repos) -> None:
    pw = await _get_wizard(state)
    v = await repos.phones.variant(pw.get("variant_id", 0))
    if not v:
        await callback.answer("Jarayon eskirgan, qaytadan boshlang.", show_alert=True)
        return
    if callback_data.action == "back_box":
        await safe_edit(callback, f"{_title(v)}\n\n<b>3/4.</b> Qutisi va hujjatlari bormi?", box_kb())
        await callback.answer()
        return
    if callback_data.value not in BOX:
        await callback.answer()
        return
    await _set_wizard(state, box=callback_data.value)
    await safe_edit(
        callback,
        f"{_title(v)}\n\n<b>4/4.</b> Telefon ta'mirlanganmi? (ekran, batareya yoki boshqa detal almashganmi)",
        repaired_kb(),
    )
    await callback.answer()


@router.callback_query(PhoneCB.filter(F.action == "rep"))
async def cb_repaired(callback: CallbackQuery, callback_data: PhoneCB, state: FSMContext, repos: Repos) -> None:
    if callback_data.value not in REPAIRED:
        await callback.answer()
        return
    pw = await _set_wizard(state, repaired=callback_data.value)
    if not {"condition", "battery", "box"} <= pw.keys():
        await callback.answer("Jarayon eskirgan, qaytadan boshlang.", show_alert=True)
        return
    answers = PriceAnswers(pw["condition"], pw["battery"], pw["box"], pw["repaired"])
    await _show_result(callback, state, repos, answers)


# ------------------------------------------------------------------ natija
async def _show_result(callback: CallbackQuery, state: FSMContext, repos: Repos, answers: PriceAnswers) -> None:
    pw = await _get_wizard(state)
    v = await repos.phones.variant(pw.get("variant_id", 0))
    if not v:
        await callback.answer("Jarayon eskirgan, qaytadan boshlang.", show_alert=True)
        return

    factors = await repos.settings.price_factors()
    spread = await repos.settings.get_float("price_spread")
    reports = await repos.phones.approved_reports(v["id"])
    result = estimate(v["base_price"], answers, factors, spread, reports)
    rate = await repos.settings.get_float("usd_rate") or 1

    lines = [
        _title(v),
        "━━━━━━━━━━━━━━━",
        f"• Holati: {_plain_label(CONDITIONS, answers.condition)}",
    ]
    if answers.condition != "new":
        lines += [
            f"• Batareya: {_plain_label(BATTERY, answers.battery)}",
            f"• Komplekt: {_plain_label(BOX, answers.box)}",
            f"• Ta'mir: {_plain_label(REPAIRED, answers.repaired)}",
        ]
    lines += [
        "━━━━━━━━━━━━━━━",
        f"💰 <b>Taxminiy narx:</b> {format_sum(result.low)} – {format_sum(result.high)} so'm",
        f"📊 O'rtacha: <b>{format_sum(result.mid)} so'm</b>  (~ ${format_sum(result.mid / rate)})",
    ]
    if result.reports_used:
        lines.append(f"👥 {result.reports_used} ta foydalanuvchining haqiqiy sotuv narxi hisobga olindi")
    try:
        updated = datetime.strptime(v["updated_at"], "%Y-%m-%d %H:%M:%S").strftime("%d.%m.%Y")
        lines.append(f"🕐 Narx bazasi yangilangan: {updated}")
    except (ValueError, TypeError):
        pass
    lines += [
        "",
        "<i>⚠️ Bu O'zbekiston bozori bo'yicha taxminiy narx. Haqiqiy narx rangi, "
        "region, kafolat va savdolashuvga qarab farq qilishi mumkin.</i>",
    ]
    if answers.condition == "poor":
        lines.append("<i>🔧 Nosoz telefonlarning narxi nosozlik turiga qarab juda farq qiladi.</i>")

    await _set_wizard(state, condition=answers.condition)
    await repos.stats.log(callback.from_user.id, "price_check", v["id"])
    await safe_edit(callback, "\n".join(lines), result_kb(v["id"], v["model_id"]))
    await callback.answer()


# ------------------------------------------------------------------ qidiruv
@router.callback_query(PhoneCB.filter(F.action == "search"))
async def cb_search(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(PhoneStates.search)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            "🔍 Telefon modelini yozing.\n<i>Masalan: iphone 13, s24 ultra, redmi note 13</i>",
            reply_markup=cancel_menu(),
        )
    await callback.answer()


@router.message(PhoneStates.search, F.text, NOT_MENU)
async def search_models(message: Message, state: FSMContext, repos: Repos, is_admin: bool) -> None:
    models = await repos.phones.search_models(message.text)
    if not models:
        await message.answer(
            "😕 Bunday model topilmadi. Boshqacha yozib ko'ring yoki ro'yxatdan tanlang.",
            reply_markup=brands_kb(await repos.phones.brands()),
        )
        return
    await state.set_state(None)
    await message.answer("✅ Topildi:", reply_markup=main_menu(is_admin))
    await message.answer("Modelni tanlang 👇", reply_markup=search_models_kb(models))


# ------------------------------------------------------------------ haqiqiy narxni ulashish
@router.callback_query(PhoneCB.filter(F.action == "report"))
async def cb_report(callback: CallbackQuery, callback_data: PhoneCB, state: FSMContext, repos: Repos) -> None:
    if await repos.phones.user_reports_today(callback.from_user.id) >= MAX_REPORTS_PER_DAY:
        await callback.answer("Bugun yetarlicha narx yubordingiz. Rahmat!", show_alert=True)
        return
    v = await repos.phones.variant(callback_data.id)
    pw = await _get_wizard(state)
    if not v or "condition" not in pw:
        await callback.answer("Jarayon eskirgan, qaytadan boshlang.", show_alert=True)
        return
    await _set_wizard(state, report_variant=v["id"])
    await state.set_state(PhoneStates.report_price)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            f"{_title(v)}\nHolati: {_plain_label(CONDITIONS, pw['condition'])}\n\n"
            "💬 Shu telefonni yaqinda <b>qanchaga sotdingiz yoki sotib oldingiz?</b>\n"
            "<i>Masalan: 4 500 000 yoki 4.5 mln yoki $350</i>\n\n"
            "Ma'lumotingiz admin tekshirgandan so'ng narxlarni aniqlashtirishga yordam beradi.",
            reply_markup=cancel_menu(),
        )
    await callback.answer()


@router.message(PhoneStates.report_price, F.text, NOT_MENU)
async def report_price(message: Message, state: FSMContext, repos: Repos, is_admin: bool) -> None:
    pw = await _get_wizard(state)
    v = await repos.phones.variant(pw.get("report_variant", 0))
    if not v:
        await state.set_state(None)
        await message.answer("Jarayon eskirgan.", reply_markup=main_menu(is_admin))
        return
    value, currency = parse_price_with_currency(message.text)
    if value and currency == "usd":
        value = int(value * (await repos.settings.get_float("usd_rate")))
    if not value:
        await message.answer("❗ Narxni tushunmadim. Raqam bilan yozing, masalan: 4 500 000")
        return
    if not (v["base_price"] * 0.2 <= value <= v["base_price"] * 3):
        await message.answer(
            f"🤔 {format_sum(value)} so'm bu model uchun juda g'ayrioddiy narx. "
            "Tekshirib, qaytadan yozing yoki ❌ Bekor qilish ni bosing."
        )
        return
    await repos.phones.add_report(v["id"], message.from_user.id, pw.get("condition", "good"), value)
    await state.set_state(None)
    await message.answer(
        "🙏 Rahmat! Ma'lumotingiz qabul qilindi va tekshiruvdan so'ng hisobga olinadi.",
        reply_markup=main_menu(is_admin),
    )
