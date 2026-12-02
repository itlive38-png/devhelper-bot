"""Hech bir handler mos kelmagan xabarlar uchun."""
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.keyboards.user import ai_start_kb, main_menu

router = Router(name="fallback")


@router.message(F.text)
async def unknown_text(message: Message, is_admin: bool) -> None:
    await message.answer(
        "🤔 Bu buyruqni tushunmadim. Menyudan bo'limni tanlang.\n\n"
        "Agar bu dasturlash bo'yicha savol bo'lsa, AI yordamchiga bering 👇",
        reply_markup=ai_start_kb(),
    )
    await message.answer("📋 Bosh menyu:", reply_markup=main_menu(is_admin))


@router.message()
async def unknown_other(message: Message, is_admin: bool) -> None:
    await message.answer("📋 Menyudan bo'limni tanlang:", reply_markup=main_menu(is_admin))


@router.callback_query()
async def stale_callback(callback: CallbackQuery) -> None:
    await callback.answer("Bu tugma eskirgan. Menyudan qaytadan tanlang.", show_alert=True)
