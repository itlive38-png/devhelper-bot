"""Dollar kursini O'zbekiston Markaziy banki (cbu.uz) ochiq API'sidan olish."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime

import aiohttp

from app.database import Repos

log = logging.getLogger(__name__)

CBU_URL = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/USD/"
REFRESH_EVERY = 6 * 60 * 60  # 6 soat


async def fetch_usd_rate(timeout: float = 10) -> float | None:
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
            async with session.get(CBU_URL) as resp:
                if resp.status != 200:
                    log.warning("CBU javobi: %s", resp.status)
                    return None
                data = await resp.json(content_type=None)
        rate = float(str(data[0]["Rate"]).replace(",", "."))
        return rate if rate > 0 else None
    except Exception as exc:  # tarmoq xatosi botni to'xtatmasligi kerak
        log.warning("Dollar kursini olib bo'lmadi: %s", exc)
        return None


async def refresh_rate(repos: Repos) -> float | None:
    if not await repos.settings.get_bool("usd_rate_auto"):
        return None
    rate = await fetch_usd_rate()
    if rate:
        await repos.settings.set("usd_rate", f"{rate:.2f}")
        await repos.settings.set("usd_rate_updated", datetime.now().strftime("%d.%m.%Y %H:%M"))
        log.info("Dollar kursi yangilandi: %.2f", rate)
    return rate


async def rate_updater_loop(repos: Repos) -> None:
    while True:
        await refresh_rate(repos)
        await asyncio.sleep(REFRESH_EVERY)
