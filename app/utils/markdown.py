"""AI javobidagi Markdown ni Telegram HTML formatiga xavfsiz o'tkazish.

Telegram HTML faqat cheklangan teglarni qo'llaydi va xabar 4096 belgidan
oshmasligi kerak. Shuning uchun matn bloklarga ajratiladi va teglar hech
qachon ikki xabar orasida bo'linib qolmaydi.
"""
from __future__ import annotations

import re

from .text import esc

FENCE = re.compile(r"```([\w+#.-]*)[ \t]*\n(.*?)(?:```|\Z)", re.S)
INLINE_CODE = re.compile(r"`([^`\n]+)`")
BOLD = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
ITALIC = re.compile(r"(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])")
STRIKE = re.compile(r"~~(.+?)~~")
LINK = re.compile(r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
BULLET = re.compile(r"^(\s*)[-*+]\s+")
HR = re.compile(r"^\s*([-*_])\s*(\1\s*){2,}$")

SAFE_LIMIT = 3900


def _inline(text: str) -> str:
    placeholders: list[str] = []

    def keep(html: str) -> str:
        placeholders.append(html)
        return f"\x00{len(placeholders) - 1}\x00"

    # kod va havolalarni avval himoyalaymiz, ular ichida formatlash bo'lmasligi kerak
    text = INLINE_CODE.sub(lambda m: keep(f"<code>{esc(m.group(1))}</code>"), text)
    text = LINK.sub(lambda m: keep(f'<a href="{esc(m.group(2))}">{esc(m.group(1))}</a>'), text)
    text = esc(text)
    text = BOLD.sub(lambda m: f"<b>{m.group(1) or m.group(2)}</b>", text)
    text = STRIKE.sub(lambda m: f"<s>{m.group(1)}</s>", text)
    text = ITALIC.sub(lambda m: f"<i>{m.group(1)}</i>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: placeholders[int(m.group(1))], text)


def _text_line(line: str) -> str:
    if HR.match(line):
        return "──────────"
    h = HEADING.match(line)
    if h:
        return f"<b>{_inline(h.group(1))}</b>"
    b = BULLET.match(line)
    if b:
        indent = "  " * (len(b.group(1)) // 2)
        return f"{indent}• {_inline(line[b.end():])}"
    if line.lstrip().startswith(">"):
        return f"┃ <i>{_inline(line.lstrip()[1:].strip())}</i>"
    return _inline(line)


def _code_blocks(code: str, lang: str, limit: int) -> list[str]:
    cls = f' class="language-{esc(lang)}"' if lang else ""
    wrap_len = len(f"<pre><code{cls}></code></pre>")
    blocks, current = [], ""
    for line in code.rstrip("\n").split("\n"):
        piece = esc(line)
        candidate = f"{current}\n{piece}" if current else piece
        if len(candidate) + wrap_len > limit and current:
            blocks.append(current)
            current = piece[: limit - wrap_len]
        else:
            current = candidate[: limit - wrap_len]
    if current or not blocks:
        blocks.append(current)
    return [f"<pre><code{cls}>{b}</code></pre>" for b in blocks]


def md_to_tg_blocks(md: str, limit: int = SAFE_LIMIT) -> list[str]:
    """Markdown -> HTML bloklar ro'yxati (har biri limitdan kichik)."""
    blocks: list[str] = []
    pos = 0
    for m in FENCE.finditer(md):
        blocks.extend(_text_blocks(md[pos:m.start()], limit))
        blocks.extend(_code_blocks(m.group(2), m.group(1), limit))
        pos = m.end()
    blocks.extend(_text_blocks(md[pos:], limit))
    return blocks  # bo'sh qatorlar paragraflar orasidagi masofa uchun saqlanadi


def _text_blocks(text: str, limit: int) -> list[str]:
    out = []
    for line in text.strip("\n").split("\n"):
        html = _text_line(line)
        while len(html) > limit:  # juda uzun qator (kamdan-kam)
            out.append(esc(line[: limit // 2]))
            line = line[limit // 2:]
            html = _text_line(line)
        out.append(html)
    return out


def md_to_tg_messages(md: str, limit: int = SAFE_LIMIT) -> list[str]:
    """Bloklarni Telegram xabarlariga yig'adi."""
    messages: list[str] = []
    current = ""
    for block in md_to_tg_blocks(md, limit):
        candidate = f"{current}\n{block}" if current else block
        if len(candidate) > limit:
            messages.append(current)
            current = block
        else:
            current = candidate
    if current.strip():
        messages.append(current)
    # ketma-ket bo'sh qatorlarni qisqartiramiz
    cleaned = [re.sub(r"\n{3,}", "\n\n", m).strip() for m in messages]
    return [m for m in cleaned if m] or ["…"]
