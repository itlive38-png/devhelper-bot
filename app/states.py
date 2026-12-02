"""Bir necha qadamli jarayonlar uchun holatlar (FSM)."""
from aiogram.fsm.state import State, StatesGroup


class AIStates(StatesGroup):
    chat = State()


class SearchStates(StatesGroup):
    query = State()


class PhoneStates(StatesGroup):
    search = State()
    report_price = State()


class AdminStates(StatesGroup):
    broadcast = State()
    user_lookup = State()
    lang_new = State()
    lang_rename = State()
    lang_section = State()
    tip_new = State()
    quiz_new = State()
    phone_add = State()
    phone_price = State()
    excel_import = State()
    setting_value = State()
    factor_value = State()
