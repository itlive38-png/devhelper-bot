from aiogram import Router

from . import content, panel, phones


def get_admin_router() -> Router:
    router = Router(name="admin")
    router.include_routers(panel.router, content.router, phones.router)
    return router
