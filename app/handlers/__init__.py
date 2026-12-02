"""Barcha routerlarni to'g'ri tartibda yig'ish.

Tartib muhim: avval umumiy buyruqlar, keyin admin, keyin bo'limlar,
eng oxirida esa hech narsa mos kelmaganda ishlaydigan fallback.
"""
from aiogram import Router

from . import ai_chat, common, fallback, languages, phones, quiz
from .admin import get_admin_router


def setup_routers() -> Router:
    root = Router(name="root")
    root.include_routers(
        common.router,
        get_admin_router(),
        languages.router,
        quiz.router,
        phones.router,
        ai_chat.router,
        fallback.router,
    )
    return root
