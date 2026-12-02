"""SQLite bilan asinxron ishlash uchun yupqa qatlam.

Standart `sqlite3` moduli alohida oqimda (thread) ishlatiladi, shuning uchun
bot asosiy siklini to'xtatib qo'ymaydi va qo'shimcha kutubxona talab qilmaydi.
"""
from __future__ import annotations

import asyncio
import sqlite3
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY,           -- Telegram user id
    full_name   TEXT NOT NULL DEFAULT '',
    username    TEXT,
    is_banned   INTEGER NOT NULL DEFAULT 0,
    is_admin    INTEGER NOT NULL DEFAULT 0,
    is_premium  INTEGER NOT NULL DEFAULT 0,    -- AI limiti oshirilgan foydalanuvchi
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    last_seen   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS languages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT NOT NULL UNIQUE,
    name       TEXT NOT NULL,
    emoji      TEXT NOT NULL DEFAULT '💻',
    position   INTEGER NOT NULL DEFAULT 0,
    is_active  INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS language_sections (
    language_id INTEGER NOT NULL REFERENCES languages(id) ON DELETE CASCADE,
    section     TEXT NOT NULL,
    content     TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (language_id, section)
);

CREATE TABLE IF NOT EXISTS tips (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    language_id INTEGER REFERENCES languages(id) ON DELETE CASCADE,
    text        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    language_id INTEGER NOT NULL REFERENCES languages(id) ON DELETE CASCADE,
    question    TEXT NOT NULL,
    options     TEXT NOT NULL,                 -- JSON ro'yxat
    correct     INTEGER NOT NULL,
    explanation TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS quiz_polls (
    poll_id     TEXT PRIMARY KEY,
    user_id     INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    correct     INTEGER NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS quiz_scores (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    correct INTEGER NOT NULL DEFAULT 0,
    total   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ai_usage (
    user_id INTEGER NOT NULL,
    day     TEXT NOT NULL,
    count   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, day)
);

CREATE TABLE IF NOT EXISTS ai_messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    role       TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_ai_messages_user ON ai_messages(user_id, id);

CREATE TABLE IF NOT EXISTS phone_brands (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE,
    position INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS phone_models (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id     INTEGER NOT NULL REFERENCES phone_brands(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    release_year INTEGER,
    position     INTEGER NOT NULL DEFAULT 0,
    UNIQUE (brand_id, name)
);

CREATE TABLE IF NOT EXISTS phone_variants (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id   INTEGER NOT NULL REFERENCES phone_models(id) ON DELETE CASCADE,
    storage    TEXT NOT NULL,                  -- masalan "128GB" yoki "8/256GB"
    base_price INTEGER NOT NULL,               -- so'mda, ishlatilgan "ideal" holat narxi
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (model_id, storage)
);

CREATE TABLE IF NOT EXISTS price_reports (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    variant_id INTEGER NOT NULL REFERENCES phone_variants(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL,
    condition  TEXT NOT NULL,
    price      INTEGER NOT NULL,
    status     TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER,
    kind       TEXT NOT NULL,                  -- lang_view, price_check, ai_question, quiz ...
    ref        TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_events_kind ON events(kind, created_at);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class Database:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self._conn: sqlite3.Connection | None = None
        self._lock = asyncio.Lock()

    # ---------- ulanish ----------
    def connect_sync(self) -> None:
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)
        conn.commit()
        self._conn = conn

    async def connect(self) -> None:
        await asyncio.to_thread(self.connect_sync)

    async def close(self) -> None:
        if self._conn is not None:
            conn, self._conn = self._conn, None
            await asyncio.to_thread(conn.close)

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("Database.connect() chaqirilmagan")
        return self._conn

    # ---------- so'rovlar ----------
    async def _run(self, fn, *args):
        async with self._lock:
            return await asyncio.to_thread(fn, *args)

    def _execute(self, sql: str, params: Sequence[Any]) -> int:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur.rowcount

    def _insert(self, sql: str, params: Sequence[Any]) -> int:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return int(cur.lastrowid or 0)

    def _executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> int:
        cur = self.conn.executemany(sql, rows)
        self.conn.commit()
        return cur.rowcount

    def _fetchone(self, sql: str, params: Sequence[Any]):
        row = self.conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def _fetchall(self, sql: str, params: Sequence[Any]):
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def _transaction(self, statements: list[tuple[str, Sequence[Any]]]) -> None:
        try:
            for sql, params in statements:
                self.conn.execute(sql, params)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    async def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        """O'zgargan qatorlar sonini qaytaradi."""
        return await self._run(self._execute, sql, params)

    async def insert(self, sql: str, params: Sequence[Any] = ()) -> int:
        """Yangi qatorning id raqamini qaytaradi."""
        return await self._run(self._insert, sql, params)

    async def executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> int:
        return await self._run(self._executemany, sql, list(rows))

    async def fetchone(self, sql: str, params: Sequence[Any] = ()) -> dict | None:
        return await self._run(self._fetchone, sql, params)

    async def fetchall(self, sql: str, params: Sequence[Any] = ()) -> list[dict]:
        return await self._run(self._fetchall, sql, params)

    async def fetchval(self, sql: str, params: Sequence[Any] = ()):
        row = await self.fetchone(sql, params)
        return next(iter(row.values())) if row else None

    async def transaction(self, statements: list[tuple[str, Sequence[Any]]]) -> None:
        await self._run(self._transaction, statements)
