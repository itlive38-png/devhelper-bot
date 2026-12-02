"""Inline tugmalar uchun callback ma'lumotlari (har biri 64 baytdan oshmaydi)."""
from aiogram.filters.callback_data import CallbackData


class LangCB(CallbackData, prefix="l"):
    action: str              # list | open | sec | tips
    lang_id: int = 0
    section: str = ""
    page: int = 0


class QuizCB(CallbackData, prefix="q"):
    action: str              # menu | play | top
    lang_id: int = 0


class PhoneCB(CallbackData, prefix="p"):
    action: str              # brands | brand | model | var | cond | bat | box | rep | again | report | search
    id: int = 0
    value: str = ""
    page: int = 0


class AICB(CallbackData, prefix="ai"):
    action: str              # start | reset | exit


class SearchCB(CallbackData, prefix="s"):
    lang_id: int
    section: str


class AdminCB(CallbackData, prefix="a"):
    action: str
    id: int = 0
    value: str = ""
    page: int = 0
