"""DevHelper bot — ishga tushirish nuqtasi.

    python bot.py
"""
from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeChat, ErrorEvent, LinkPreviewOptions

from app.config import Config, load_config
from app.data.seeder import seed_all
from app.database import Database, Repos
from app.handlers import setup_routers
from app.middlewares import SubscriptionMiddleware, ThrottlingMiddleware, UserMiddleware
from app.services.ai import AIService
from app.services.currency import rate_updater_loop

log = logging.getLogger("devbot")

USER_COMMANDS = [
    BotCommand(command="start", description="Bosh menyu"),
    BotCommand(command="ai", description="AI yordamchi"),
    BotCommand(command="phone", description="Telefon narxi"),
    BotCommand(command="languages", description="Dasturlash tillari"),
    BotCommand(command="quiz", description="Test"),
    BotCommand(command="tip", description="Kunning maslahati"),
    BotCommand(command="search", description="Qidiruv"),
    BotCommand(command="top", description="Reyting"),
    BotCommand(command="help", description="Yordam"),
    BotCommand(command="cancel", description="Bekor qilish"),
]


async def set_commands(bot: Bot, config: Config) -> None:
    await bot.set_my_commands(USER_COMMANDS)
    admin_commands = [*USER_COMMANDS, BotCommand(command="admin", description="Admin panel")]
    for admin_id in config.admin_ids:
        try:
            await bot.set_my_commands(admin_commands, scope=BotCommandScopeChat(chat_id=admin_id))
        except Exception:
            # admin hali botga /start bosmagan bo'lishi mumkin
            pass


async def periodic_cleanup(repos: Repos) -> None:
    while True:
        try:
            await repos.quiz.cleanup_polls()
        except Exception:
            log.exception("Tozalashda xato")
        await asyncio.sleep(24 * 60 * 60)


async def run_webhook(bot: Bot, dp: Dispatcher, config: Config) -> None:
    """Server (masalan Render) rejimi: Telegram yangilanishlarni HTTP orqali yuboradi."""
    from aiohttp import web
    from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

    path = "/telegram/webhook"
    async def index(_: web.Request) -> web.Response:
        return web.Response(text="DevHelper bot ishlayapti")

    async def health(_: web.Request) -> web.Response:
        return web.json_response({"ok": True})

    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/health", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=config.webhook_secret).register(app, path=path)
    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, host="0.0.0.0", port=config.port).start()
    await bot.set_webhook(
        url=config.webhook_base.rstrip("/") + path,
        secret_token=config.webhook_secret,
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=False,
    )
    log.info("Webhook rejimi: %s (port %s)", config.webhook_base, config.port)
    try:
        await asyncio.Event().wait()  # to'xtatilguncha ishlaydi
    finally:
        await runner.cleanup()


def is_paused() -> bool:
    """BOT_PAUSED=1 bo'lsa bot ishga tushmaydi (vaqtincha to'xtatish uchun)."""
    import os

    return os.getenv("BOT_PAUSED", "").strip().lower() in {"1", "true", "yes", "ha"}


async def main() -> None:
    if is_paused():
        logging.basicConfig(level="INFO", stream=sys.stdout)
        log.warning("Bot to'xtatilgan (BOT_PAUSED=1). Qayta yoqish uchun BOT_PAUSED=0 qiling.")
        return
    config = load_config()
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s | %(levelname)-7s | %(name)s: %(message)s",
        stream=sys.stdout,
    )
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)

    db = Database(config.db_path)
    await db.connect()
    repos = Repos(db)
    await repos.settings.init_defaults()
    await seed_all(repos)

    ai = AIService(config)
    if not ai.available:
        log.warning("AI kaliti (GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY yoki ANTHROPIC_API_KEY) berilmagan — AI yordamchi o'chiq ishlaydi")

    bot = Bot(
        config.bot_token,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview=LinkPreviewOptions(is_disabled=True),
        ),
    )
    # repos, config va ai barcha handlerlarga argument sifatida uzatiladi
    dp = Dispatcher(storage=MemoryStorage(), repos=repos, config=config, ai=ai)

    dp.update.outer_middleware(UserMiddleware(repos, config))
    dp.message.outer_middleware(ThrottlingMiddleware(rate=0.6))
    subscription = SubscriptionMiddleware(repos)
    dp.message.outer_middleware(subscription)
    dp.callback_query.outer_middleware(subscription)

    dp.include_router(setup_routers())

    @dp.errors()
    async def on_error(event: ErrorEvent) -> bool:
        log.exception("Handler xatosi: %s", event.exception, exc_info=event.exception)
        update = event.update
        try:
            if update.message:
                await update.message.answer("⚠️ Kutilmagan xato yuz berdi. Iltimos, qaytadan urinib ko'ring.")
            elif update.callback_query:
                await update.callback_query.answer("⚠️ Xato yuz berdi, qaytadan urinib ko'ring.", show_alert=True)
        except Exception:
            pass
        return True

    background = [
        asyncio.create_task(rate_updater_loop(repos)),
        asyncio.create_task(periodic_cleanup(repos)),
    ]

    me = await bot.get_me()
    log.info("Bot ishga tushdi: @%s", me.username)
    await set_commands(bot, config)
    try:
        if config.webhook_base:
            await run_webhook(bot, dp, config)
        else:
            await bot.delete_webhook(drop_pending_updates=True)
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        for task in background:
            task.cancel()
        await db.close()
        await bot.session.close()
        log.info("Bot to'xtatildi")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
