"""Bo'sh bazani boshlang'ich ma'lumotlar bilan to'ldirish."""
from __future__ import annotations

import logging

from app.database import Repos
from app.utils.text import code_block, esc, simple_md

from .seed_languages import GENERAL_TIPS, LANGUAGES
from .seed_phones import PHONES, variant_prices

log = logging.getLogger(__name__)


def build_sections(lang: dict) -> dict[str, str]:
    """Seed ma'lumotidan Telegram HTML formatidagi bo'limlarni yasaydi."""
    code_lang, code, explanation = lang["example"]
    return {
        "about": simple_md(lang["about"]),
        "capabilities": "\n".join(f"✅ {simple_md(item)}" for item in lang["capabilities"]),
        "examples": f"{code_block(code, code_lang)}\n💬 {simple_md(explanation)}",
        "roadmap": "\n".join(f"<b>{i}.</b> {simple_md(step)}" for i, step in enumerate(lang["roadmap"], 1)),
        "resources": "\n".join(f'🔹 <a href="{esc(url)}">{esc(title)}</a>' for title, url in lang["resources"]),
    }


async def seed_languages(repos: Repos) -> int:
    if await repos.languages.list(only_active=False):
        return 0
    for lang in LANGUAGES:
        lang_id = await repos.languages.create(lang["name"], lang["emoji"], lang["slug"])
        for section, content in build_sections(lang).items():
            await repos.languages.set_section(lang_id, section, content)
        for tip in lang["tips"]:
            await repos.languages.add_tip(lang_id, simple_md(tip))
        for question, options, correct, explanation in lang["quiz"]:
            await repos.quiz.add_question(lang_id, question.replace("`", ""), options, correct, explanation)
    for tip in GENERAL_TIPS:
        await repos.languages.add_tip(None, simple_md(tip))
    log.info("Boshlang'ich tillar qo'shildi: %d ta", len(LANGUAGES))
    return len(LANGUAGES)


async def seed_phones(repos: Repos) -> int:
    if (await repos.phones.counts())["variants"]:
        return 0
    rate = await repos.settings.get_float("usd_rate")
    total = 0
    for brand, models in PHONES.items():
        brand_id = await repos.phones.get_or_create_brand(brand)
        for name, year, base_usd, storages in models:
            model_id = await repos.phones.get_or_create_model(brand_id, name, year)
            for storage, usd in variant_prices(base_usd, storages).items():
                uzs = int(round(usd * rate / 10_000) * 10_000)
                await repos.phones.upsert_variant(model_id, storage, uzs)
                total += 1
    log.info("Namunaviy telefon narxlari qo'shildi: %d ta variant", total)
    return total


async def seed_all(repos: Repos) -> None:
    await seed_languages(repos)
    await seed_phones(repos)
