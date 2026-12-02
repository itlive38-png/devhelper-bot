"""Matn bilan ishlash uchun yordamchi funksiyalar (Telegram HTML formati)."""
from __future__ import annotations

import html
import re

TELEGRAM_LIMIT = 4096
_INLINE_CODE = re.compile(r"`([^`\n]+)`")
_BOLD = re.compile(r"\*\*([^*\n]+)\*\*")


def esc(text: str | None) -> str:
    return html.escape(text or "", quote=False)


def simple_md(text: str) -> str:
    """Oddiy matnni xavfsiz HTML ga aylantiradi: `kod` va **qalin** qo'llab-quvvatlanadi."""
    out = esc(text)
    out = _INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", out)
    out = _BOLD.sub(lambda m: f"<b>{m.group(1)}</b>", out)
    return out


def code_block(code: str, lang: str = "") -> str:
    cls = f' class="language-{lang}"' if lang else ""
    return f"<pre><code{cls}>{esc(code.strip())}</code></pre>"


def format_sum(value: float | int) -> str:
    """5150000 -> '5 150 000'"""
    return f"{int(round(value)):,}".replace(",", " ")


def round_price(value: float, step: int = 50_000) -> int:
    return int(round(value / step) * step)


def parse_price(raw: str) -> int | None:
    """'5 150 000', '5.15 mln', "5150000 so'm" kabi kiritishdan sonni ajratadi.

    Valyutani ham bilish kerak bo'lsa ($400) parse_price_with_currency ishlating.
    """
    value, _ = parse_price_with_currency(raw)
    return value


def parse_price_with_currency(raw: str) -> tuple[int | None, str]:
    s = raw.lower().strip().replace("so'm", "").replace("сум", "").replace("som", "")
    currency = "uzs"
    if "$" in s or "usd" in s or "dollar" in s:
        currency = "usd"
        s = s.replace("$", "").replace("usd", "").replace("dollar", "")
    multiplier = 1
    if "mln" in s or "млн" in s or "million" in s:
        multiplier = 1_000_000
        s = s.replace("million", "").replace("mln", "").replace("млн", "")
    elif "ming" in s or "k" in s:
        multiplier = 1_000
        s = s.replace("ming", "").replace("k", "")
    s = s.replace(" ", "").replace(" ", "")
    if multiplier > 1:
        s = s.replace(",", ".")
    else:
        s = s.replace(",", "").replace(".", "")
    try:
        value = float(s) * multiplier
    except ValueError:
        return None, currency
    if value <= 0:
        return None, currency
    return int(value), currency


def split_message(text: str, limit: int = TELEGRAM_LIMIT) -> list[str]:
    """Uzun matnni Telegram chegarasiga mos bo'laklarga ajratadi (qatorlar bo'yicha)."""
    if len(text) <= limit:
        return [text]
    parts: list[str] = []
    current = ""
    for line in text.split("\n"):
        while len(line) > limit:
            if current:
                parts.append(current)
                current = ""
            parts.append(line[:limit])
            line = line[limit:]
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > limit:
            parts.append(current)
            current = line
        else:
            current = candidate
    if current:
        parts.append(current)
    return parts


def user_link(user_id: int, name: str | None) -> str:
    return f'<a href="tg://user?id={user_id}">{esc(name or str(user_id))}</a>'


def is_balanced_html(fragment: str) -> bool:
    """Telegram HTML bo'lagidagi teglar to'g'ri yopilganini tekshiradi."""
    from html.parser import HTMLParser

    class _P(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.stack: list[str] = []
            self.ok = True

        def handle_starttag(self, tag, attrs):
            self.stack.append(tag)

        def handle_endtag(self, tag):
            if not self.stack or self.stack.pop() != tag:
                self.ok = False

    p = _P()
    p.feed(fragment)
    p.close()
    return p.ok and not p.stack


def first_paragraph(html_text: str, max_len: int = 700) -> str:
    """Kartochka uchun birinchi paragraf (teglari buzilmagan bo'lsa)."""
    para = html_text.split("\n\n")[0].strip()
    if len(para) > max_len or not is_balanced_html(para):
        return ""
    return para
