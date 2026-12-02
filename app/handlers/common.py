"""/start, /help, bosh menyu va bekor qilish."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.keyboards.user import Btn, main_menu
from app.utils.text import esc

router = Router(name="common")

HELP_TEXT = """<b>ℹ️ Bot imkoniyatlari</b>

📚 <b>Dasturlash tillari</b> — 14 ta til bo'yicha ma'lumot, kod misollari, yo'l xaritasi va foydali manbalar.
🤖 <b>AI yordamchi</b> — dasturlash bo'yicha istalgan savolga javob, kodni tushuntirish va xatoni topish.
📱 <b>Telefon narxi</b> — model va holatiga qarab O'zbekiston bozoridagi taxminiy narx.
📝 <b>Test</b> — bilimingizni sinab ko'ring va reytingga chiqing.
💡 <b>Kunning maslahati</b> — har kuni yangi foydali maslahat.
🔍 <b>Qidiruv</b> — barcha materiallar ichidan qidirish.

<b>Buyruqlar:</b>
/start — bosh menyu
/ai — AI yordamchi
/phone — telefon narxi
/quiz — test
/help — yordam
/cancel — joriy amalni bekor qilish"""


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, is_admin: bool) -> None:
    await state.clear()
    name = esc(message.from_user.first_name if message.from_user else "")
    await message.answer(
        f"👋 Assalomu alaykum, <b>{name}</b>!\n\n"
        "Men <b>DevHelper</b> botman. Dasturlash tillari bo'yicha ma'lumot beraman, "
        "AI orqali savollaringizga javob beraman va telefonlarning taxminiy narxini hisoblayman.\n\n"
        "Quyidagi menyudan bo'limni tanlang 👇",
        reply_markup=main_menu(is_admin),
    )


@router.message(Command("help"))
@router.message(F.text == Btn.HELP)
async def cmd_help(message: Message, state: FSMContext, is_admin: bool) -> None:
    await state.clear()
    await message.answer(HELP_TEXT, reply_markup=main_menu(is_admin))


@router.message(Command("cancel"))
@router.message(F.text.in_({Btn.CANCEL, Btn.BACK}))
async def cmd_cancel(message: Message, state: FSMContext, is_admin: bool) -> None:
    had_state = await state.get_state() is not None
    await state.clear()
    await message.answer(
        "❌ Bekor qilindi. Bosh menyu:" if had_state else "🏠 Bosh menyu:",
        reply_markup=main_menu(is_admin),
    )
