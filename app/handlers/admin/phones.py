"""Admin: telefonlar bazasi va narxlarni boshqarish."""
from __future__ import annotations

from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app.database import Repos, normalize_storage
from app.keyboards.admin import (
    admin_brands_kb,
    admin_models_kb,
    admin_variants_kb,
    confirm_kb,
    factors_kb,
    phones_menu_kb,
)
from app.keyboards.callbacks import AdminCB
from app.keyboards.user import NOT_MENU, cancel_menu, main_menu
from app.middlewares import IsAdmin
from app.services.excel import export_prices, import_prices
from app.services.pricing import FACTOR_GROUPS
from app.states import AdminStates
from app.utils.telegram import safe_edit
from app.utils.text import esc, format_sum, parse_price

router = Router(name="admin_phones")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

MAX_EXCEL_SIZE = 5 * 1024 * 1024


async def _phones_text(repos: Repos) -> str:
    c = await repos.phones.counts()
    rate = await repos.settings.get_float("usd_rate")
    return (
        "📱 <b>Telefonlar bazasi</b>\n\n"
        f"🏷 Brendlar: {c['brands']}\n📱 Modellar: {c['models']}\n💾 Variantlar (xotira + narx): {c['variants']}\n"
        f"💵 Kurs: 1$ = {format_sum(rate)} so'm\n\n"
        "<b>Eng qulay yo'l:</b> Excel faylni yuklab oling → narxlarni yangilang → qaytarib yuboring.\n"
        "<i>Narx — ishlatilgan, ideal holatdagi telefonning so'mdagi o'rtacha bozor narxi.</i>"
    )


@router.callback_query(AdminCB.filter(F.action == "phones"))
async def cb_phones(callback: CallbackQuery, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    await safe_edit(callback, await _phones_text(repos), phones_menu_kb())
    await callback.answer()


async def _send_phones_menu(message: Message, repos: Repos) -> None:
    await message.answer(await _phones_text(repos), reply_markup=phones_menu_kb())


# ------------------------------------------------------------------ Excel
@router.callback_query(AdminCB.filter(F.action == "xl_export"))
async def cb_export(callback: CallbackQuery, repos: Repos) -> None:
    await callback.answer("⏳ Tayyorlanmoqda...")
    data = export_prices(await repos.phones.export_rows())
    name = f"telefon_narxlari_{datetime.now():%Y%m%d}.xlsx"
    if isinstance(callback.message, Message):
        await callback.message.answer_document(
            BufferedInputFile(data, filename=name),
            caption="📥 Narxlar bazasi. Tahrirlab, «📤 Excel yuklash» orqali qaytarib yuboring.",
        )


@router.callback_query(AdminCB.filter(F.action == "xl_import"))
async def cb_import(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.excel_import)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            "📤 .xlsx faylni yuboring.\n\n"
            "Ustunlar: <b>Brend | Model | Yil | Xotira | Narx (so'm)</b>\n"
            "• Mavjud qatorlarning narxi yangilanadi\n"
            "• Yangi brend/model/xotira avtomatik qo'shiladi\n"
            "• Faylda yo'q telefonlar o'chirilmaydi",
            reply_markup=cancel_menu(),
        )
    await callback.answer()


@router.message(AdminStates.excel_import, F.document)
async def excel_import(message: Message, state: FSMContext, repos: Repos, bot: Bot) -> None:
    doc = message.document
    if not doc.file_name or not doc.file_name.lower().endswith(".xlsx"):
        await message.answer("❗ Faqat .xlsx fayl qabul qilinadi.")
        return
    if (doc.file_size or 0) > MAX_EXCEL_SIZE:
        await message.answer("❗ Fayl juda katta (maksimum 5 MB).")
        return
    status = await message.answer("⏳ Fayl o'qilmoqda...")
    buf = await bot.download(doc)
    result = import_prices(buf.read())
    if not result.rows:
        errors = "\n".join(esc(e) for e in result.errors[:15]) or "Qatorlar topilmadi."
        await status.edit_text(f"❌ Import qilinmadi.\n\n{errors}")
        return

    brands_before = (await repos.phones.counts())
    for row in result.rows:
        brand_id = await repos.phones.get_or_create_brand(row.brand)
        model_id = await repos.phones.get_or_create_model(brand_id, row.model, row.year)
        await repos.phones.upsert_variant(model_id, row.storage, row.price)
    after = await repos.phones.counts()
    await repos.settings.set("prices_updated", datetime.now().strftime("%d.%m.%Y"))
    await state.clear()

    lines = [
        "✅ <b>Import yakunlandi</b>\n",
        f"📄 Qayta ishlangan qatorlar: {len(result.rows)}",
        f"🏷 Yangi brendlar: {after['brands'] - brands_before['brands']}",
        f"📱 Yangi modellar: {after['models'] - brands_before['models']}",
        f"💾 Yangi variantlar: {after['variants'] - brands_before['variants']}",
    ]
    if result.errors:
        lines.append(f"\n⚠️ O'tkazib yuborilgan qatorlar ({len(result.errors)}):")
        lines += [f"• {esc(e)}" for e in result.errors[:15]]
    await status.edit_text("\n".join(lines))
    await message.answer("Bosh menyu:", reply_markup=main_menu(True))
    await _send_phones_menu(message, repos)


@router.message(AdminStates.excel_import, NOT_MENU)
async def excel_wrong(message: Message) -> None:
    await message.answer("❗ Iltimos, .xlsx faylni hujjat (document) sifatida yuboring.")


# ------------------------------------------------------------------ qo'lda qo'shish
ADD_HELP = (
    "➕ <b>Telefon qo'shish / narxini yangilash</b>\n\n"
    "Har bir qatorga bitta variant yozing:\n"
    "<code>Brend | Model | Yil | Xotira | Narx</code>\n\n"
    "Masalan:\n"
    "<code>Apple | iPhone 16 Pro | 2024 | 256GB | 11 500 000\n"
    "Samsung | Galaxy S25 | 2025 | 8/256GB | 7.6 mln</code>\n\n"
    "<i>Yilni bilmasangiz bo'sh qoldiring: Apple | iPhone 16 | | 128GB | 8 mln</i>"
)


@router.callback_query(AdminCB.filter(F.action == "ph_add"))
async def cb_add(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.phone_add)
    if isinstance(callback.message, Message):
        await callback.message.answer(ADD_HELP, reply_markup=cancel_menu())
    await callback.answer()


def parse_phone_lines(text: str) -> tuple[list[tuple[str, str, int | None, str, int]], list[str]]:
    rows, errors = [], []
    for n, line in enumerate((l for l in text.splitlines() if l.strip()), 1):
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 5:
            errors.append(f"{n}-qator: 5 ta qism bo'lishi kerak (| bilan ajrating)")
            continue
        brand, model, year, storage, price = parts
        year_val = int(year) if year.isdigit() and 2000 <= int(year) <= 2100 else None
        price_val = parse_price(price)
        if not brand or not model or not storage:
            errors.append(f"{n}-qator: brend, model va xotira majburiy")
        elif year and year_val is None:
            errors.append(f"{n}-qator: yil noto'g'ri")
        elif not price_val or price_val < 50_000:
            errors.append(f"{n}-qator: narx noto'g'ri")
        else:
            rows.append((brand, model, year_val, normalize_storage(storage), price_val))
    return rows, errors


@router.message(AdminStates.phone_add, F.text, NOT_MENU)
async def phone_add(message: Message, state: FSMContext, repos: Repos) -> None:
    rows, errors = parse_phone_lines(message.text)
    for brand, model, year, storage, price in rows:
        brand_id = await repos.phones.get_or_create_brand(brand)
        model_id = await repos.phones.get_or_create_model(brand_id, model, year)
        await repos.phones.upsert_variant(model_id, storage, price)
    text = f"✅ Saqlandi: {len(rows)} ta"
    if errors:
        text += "\n\n⚠️ Xatolar:\n" + "\n".join(esc(e) for e in errors[:15])
    text += "\n\nYana qo'shishingiz yoki ❌ Bekor qilish ni bosishingiz mumkin."
    await message.answer(text)


# ------------------------------------------------------------------ ko'rib chiqish va tahrirlash
@router.callback_query(AdminCB.filter(F.action == "pb"))
async def cb_admin_brands(callback: CallbackQuery, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    await safe_edit(callback, "✏️ Brendni tanlang:", admin_brands_kb(await repos.phones.brands()))
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "pm"))
async def cb_admin_models(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    brand = await repos.phones.brand(callback_data.id)
    if not brand:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    models = await repos.phones.models(brand["id"])
    await safe_edit(callback, f"🏷 <b>{esc(brand['name'])}</b> — {len(models)} ta model",
                    admin_models_kb(models, brand["id"], callback_data.page))
    await callback.answer()


async def _model_view(repos: Repos, model_id: int):
    model = await repos.phones.model(model_id)
    if not model:
        return None
    variants = await repos.phones.variants(model_id)
    lines = [f"📱 <b>{esc(model['brand_name'])} {esc(model['name'])}</b> ({model['release_year'] or '—'})\n"]
    for v in variants:
        lines.append(f"💾 {esc(v['storage'])} — <b>{format_sum(v['base_price'])}</b> so'm  "
                     f"<i>({v['updated_at'][:10]})</i>")
    if not variants:
        lines.append("<i>Variantlar yo'q</i>")
    lines.append("\n✏️ — narxni o'zgartirish, 🗑 — variantni o'chirish")
    return "\n".join(lines), admin_variants_kb(variants, model)


@router.callback_query(AdminCB.filter(F.action == "pmod"))
async def cb_admin_model(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    view = await _model_view(repos, callback_data.id)
    if not view:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    await safe_edit(callback, *view)
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "pvar"))
async def cb_variant_price(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext, repos: Repos) -> None:
    v = await repos.phones.variant(callback_data.id)
    if not v:
        await callback.answer("Topilmadi.", show_alert=True)
        return
    await state.set_state(AdminStates.phone_price)
    await state.update_data(variant_id=v["id"], model_id=v["model_id"])
    if isinstance(callback.message, Message):
        await callback.message.answer(
            f"✏️ <b>{esc(v['brand_name'])} {esc(v['model_name'])} {esc(v['storage'])}</b>\n"
            f"Hozirgi narx: {format_sum(v['base_price'])} so'm\n\n"
            "Yangi narxni yuboring (ishlatilgan, ideal holat):\n<i>Masalan: 9 800 000 yoki 9.8 mln</i>",
            reply_markup=cancel_menu(),
        )
    await callback.answer()


@router.message(AdminStates.phone_price, F.text, NOT_MENU)
async def variant_price_save(message: Message, state: FSMContext, repos: Repos) -> None:
    price = parse_price(message.text)
    if not price or price < 50_000:
        await message.answer("❗ Narx noto'g'ri. So'mda yozing, masalan: 9 800 000")
        return
    data = await state.get_data()
    await repos.phones.set_variant_price(data["variant_id"], price)
    await state.clear()
    await message.answer(f"✅ Yangi narx: {format_sum(price)} so'm", reply_markup=main_menu(True))
    view = await _model_view(repos, data["model_id"])
    if view:
        await message.answer(view[0], reply_markup=view[1])


@router.callback_query(AdminCB.filter(F.action == "var_del"))
async def cb_variant_del(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    v = await repos.phones.variant(callback_data.id)
    if not v:
        await callback.answer()
        return
    await repos.phones.delete_variant(v["id"])
    view = await _model_view(repos, v["model_id"])
    if view:
        await safe_edit(callback, *view)
    await callback.answer("🗑 O'chirildi")


@router.callback_query(AdminCB.filter(F.action.in_({"model_del", "brand_del"})))
async def cb_delete_confirm(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    if callback_data.action == "model_del":
        item = await repos.phones.model(callback_data.id)
        name = f"{item['brand_name']} {item['name']}" if item else ""
        back = AdminCB(action="pmod", id=callback_data.id)
        what = "modeli va uning barcha variantlari"
    else:
        item = await repos.phones.brand(callback_data.id)
        name = item["name"] if item else ""
        back = AdminCB(action="pm", id=callback_data.id)
        what = "brendi va uning BARCHA modellari"
    if not item:
        await callback.answer()
        return
    await safe_edit(
        callback,
        f"🗑 <b>{esc(name)}</b> {what} o'chirilsinmi?\n<i>Bu amalni qaytarib bo'lmaydi.</i>",
        confirm_kb(AdminCB(action=callback_data.action + "_ok", id=callback_data.id), back),
    )
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "model_del_ok"))
async def cb_model_del_ok(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    model = await repos.phones.model(callback_data.id)
    if model:
        await repos.phones.delete_model(model["id"])
        models = await repos.phones.models(model["brand_id"])
        await safe_edit(callback, f"🏷 <b>{esc(model['brand_name'])}</b> — {len(models)} ta model",
                        admin_models_kb(models, model["brand_id"], 0))
    await callback.answer("🗑 O'chirildi")


@router.callback_query(AdminCB.filter(F.action == "brand_del_ok"))
async def cb_brand_del_ok(callback: CallbackQuery, callback_data: AdminCB, repos: Repos) -> None:
    await repos.phones.delete_brand(callback_data.id)
    await safe_edit(callback, "✏️ Brendni tanlang:", admin_brands_kb(await repos.phones.brands()))
    await callback.answer("🗑 O'chirildi")


# ------------------------------------------------------------------ koeffitsiyentlar
FACTORS_TEXT = (
    "🧮 <b>Narx koeffitsiyentlari</b>\n\n"
    "Yakuniy narx = bazaviy narx × holat × batareya × komplekt × ta'mir.\n"
    "Masalan: «Yaxshi» = ×0.9 bo'lsa, ideal narxdan 10% arzon.\n\n"
    "O'zgartirish uchun bosing 👇"
)


@router.callback_query(AdminCB.filter(F.action == "factors"))
async def cb_factors(callback: CallbackQuery, state: FSMContext, repos: Repos) -> None:
    await state.clear()
    await safe_edit(callback, FACTORS_TEXT, factors_kb(await repos.settings.price_factors(), FACTOR_GROUPS))
    await callback.answer()


@router.callback_query(AdminCB.filter(F.action == "factor"))
async def cb_factor(callback: CallbackQuery, callback_data: AdminCB, state: FSMContext, repos: Repos) -> None:
    group, _, key = callback_data.value.partition(".")
    factors = await repos.settings.price_factors()
    if group not in factors or key not in factors[group]:
        await callback.answer()
        return
    await state.set_state(AdminStates.factor_value)
    await state.update_data(factor=callback_data.value)
    title = FACTOR_GROUPS[group][1].get(key, key)
    if isinstance(callback.message, Message):
        await callback.message.answer(
            f"🧮 <b>{title}</b>\nHozirgi qiymat: ×{factors[group][key]:g}\n\n"
            "Yangi koeffitsiyentni yuboring (0.1 dan 2 gacha, masalan 0.85):",
            reply_markup=cancel_menu(),
        )
    await callback.answer()


@router.message(AdminStates.factor_value, F.text, NOT_MENU)
async def factor_save(message: Message, state: FSMContext, repos: Repos) -> None:
    try:
        value = float(message.text.replace(",", ".").replace("×", "").replace("x", "").strip())
        if not 0.1 <= value <= 2:
            raise ValueError
    except ValueError:
        await message.answer("❗ 0.1 dan 2 gacha son kiriting, masalan 0.85")
        return
    group, _, key = (await state.get_data()).get("factor", "").partition(".")
    try:
        await repos.settings.set_price_factor(group, key, value)
    except KeyError:
        await message.answer("❗ Koeffitsiyent topilmadi.")
        await state.clear()
        return
    await state.clear()
    await message.answer("✅ Saqlandi.", reply_markup=main_menu(True))
    await message.answer(FACTORS_TEXT, reply_markup=factors_kb(await repos.settings.price_factors(), FACTOR_GROUPS))
