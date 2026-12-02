"""Ma'lumotlar bazasi bilan ishlash uchun repozitoriylar.

Har bir bo'lim (foydalanuvchilar, tillar, telefonlar ...) o'z klassiga ega.
Handlerlar SQL yozmaydi, faqat shu metodlarni chaqiradi.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .db import Database

# Bo'limlar tartibi va nomlari (tillar uchun)
SECTIONS: dict[str, str] = {
    "about": "ℹ️ Til haqida",
    "capabilities": "🛠 Nima qila oladi",
    "examples": "🧩 Kod misollari",
    "roadmap": "🗺 O'rganish yo'l xaritasi",
    "resources": "🔗 Foydali manbalar",
}

DEFAULT_PRICE_FACTORS: dict[str, dict[str, float]] = {
    "condition": {"new": 1.25, "ideal": 1.00, "good": 0.90, "fair": 0.75, "poor": 0.55},
    "battery": {"high": 1.00, "mid": 0.96, "low": 0.90},
    "box": {"yes": 1.00, "no": 0.95},
    "repaired": {"no": 1.00, "yes": 0.85},
}

DEFAULT_SETTINGS: dict[str, str] = {
    "ai_enabled": "1",
    "ai_daily_limit": "20",
    "ai_premium_limit": "100",
    "usd_rate": "12800",          # avtomatik olinmasa ishlatiladigan zaxira kurs
    "usd_rate_auto": "1",         # 1 = cbu.uz dan avtomatik yangilash
    "usd_rate_updated": "",
    "price_spread": "0.06",       # narx oralig'i: ±6%
    "price_factors": json.dumps(DEFAULT_PRICE_FACTORS),
    "required_channel": "",       # masalan @mening_kanalim (bo'sh = o'chiq)
    "prices_updated": "",
}


def _today() -> str:
    return date.today().isoformat()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


# ====================================================================
class SettingsRepo:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._cache: dict[str, str] = {}

    async def init_defaults(self) -> None:
        await self.db.executemany(
            "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
            DEFAULT_SETTINGS.items(),
        )
        rows = await self.db.fetchall("SELECT key, value FROM settings")
        self._cache = {r["key"]: r["value"] for r in rows}

    async def get(self, key: str) -> str:
        if key not in self._cache:
            value = await self.db.fetchval("SELECT value FROM settings WHERE key = ?", (key,))
            self._cache[key] = value if value is not None else DEFAULT_SETTINGS.get(key, "")
        return self._cache[key]

    async def get_int(self, key: str) -> int:
        try:
            return int(float(await self.get(key)))
        except ValueError:
            return int(float(DEFAULT_SETTINGS.get(key, "0") or 0))

    async def get_float(self, key: str) -> float:
        try:
            return float(await self.get(key))
        except ValueError:
            return float(DEFAULT_SETTINGS.get(key, "0") or 0)

    async def get_bool(self, key: str) -> bool:
        return (await self.get(key)) == "1"

    async def set(self, key: str, value: Any) -> None:
        value = str(value)
        await self.db.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._cache[key] = value

    async def price_factors(self) -> dict[str, dict[str, float]]:
        try:
            data = json.loads(await self.get("price_factors"))
        except (json.JSONDecodeError, TypeError):
            data = {}
        # Yetishmayotgan kalitlarni standart qiymatlar bilan to'ldiramiz
        merged = json.loads(json.dumps(DEFAULT_PRICE_FACTORS))
        for group, values in data.items():
            if group in merged and isinstance(values, dict):
                merged[group].update({k: float(v) for k, v in values.items() if k in merged[group]})
        return merged

    async def set_price_factor(self, group: str, key: str, value: float) -> None:
        factors = await self.price_factors()
        if group not in factors or key not in factors[group]:
            raise KeyError(f"{group}.{key}")
        factors[group][key] = round(value, 3)
        await self.set("price_factors", json.dumps(factors))


# ====================================================================
class UserRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def upsert(self, user_id: int, full_name: str, username: str | None) -> bool:
        """Foydalanuvchini saqlaydi. Yangi bo'lsa True qaytaradi."""
        exists = await self.db.fetchval("SELECT 1 FROM users WHERE id = ?", (user_id,))
        if exists:
            await self.db.execute(
                "UPDATE users SET full_name = ?, username = ?, last_seen = ? WHERE id = ?",
                (full_name, username, _now(), user_id),
            )
            return False
        await self.db.execute(
            "INSERT INTO users(id, full_name, username) VALUES (?, ?, ?)",
            (user_id, full_name, username),
        )
        return True

    async def get(self, user_id: int) -> dict | None:
        return await self.db.fetchone("SELECT * FROM users WHERE id = ?", (user_id,))

    async def find(self, query: str) -> dict | None:
        query = query.strip().lstrip("@")
        if query.isdigit():
            return await self.get(int(query))
        return await self.db.fetchone(
            "SELECT * FROM users WHERE lower(username) = lower(?)", (query,)
        )

    async def set_flag(self, user_id: int, flag: str, value: bool) -> bool:
        if flag not in {"is_banned", "is_admin", "is_premium"}:
            raise ValueError(flag)
        changed = await self.db.execute(
            f"UPDATE users SET {flag} = ? WHERE id = ?", (int(value), user_id)
        )
        return changed > 0

    async def all_active_ids(self) -> list[int]:
        rows = await self.db.fetchall("SELECT id FROM users WHERE is_banned = 0")
        return [r["id"] for r in rows]

    async def admin_ids(self) -> list[int]:
        rows = await self.db.fetchall("SELECT id FROM users WHERE is_admin = 1")
        return [r["id"] for r in rows]

    async def count(self) -> int:
        return await self.db.fetchval("SELECT COUNT(*) FROM users") or 0


# ====================================================================
class LanguageRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def list(self, only_active: bool = True) -> list[dict]:
        sql = "SELECT * FROM languages"
        if only_active:
            sql += " WHERE is_active = 1"
        return await self.db.fetchall(sql + " ORDER BY position, name")

    async def get(self, language_id: int) -> dict | None:
        return await self.db.fetchone("SELECT * FROM languages WHERE id = ?", (language_id,))

    async def get_by_slug(self, slug: str) -> dict | None:
        return await self.db.fetchone("SELECT * FROM languages WHERE slug = ?", (slug,))

    async def create(self, name: str, emoji: str = "💻", slug: str | None = None) -> int:
        slug = slug or "".join(ch for ch in name.lower() if ch.isalnum()) or "lang"
        base, n = slug, 2
        while await self.get_by_slug(slug):
            slug, n = f"{base}{n}", n + 1
        position = (await self.db.fetchval("SELECT COALESCE(MAX(position), 0) FROM languages")) + 1
        return await self.db.insert(
            "INSERT INTO languages(slug, name, emoji, position) VALUES (?, ?, ?, ?)",
            (slug, name, emoji, position),
        )

    async def update(self, language_id: int, **fields: Any) -> None:
        allowed = {"name", "emoji", "position", "is_active"}
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            return
        cols = ", ".join(f"{k} = ?" for k in fields)
        await self.db.execute(
            f"UPDATE languages SET {cols} WHERE id = ?", (*fields.values(), language_id)
        )

    async def delete(self, language_id: int) -> None:
        await self.db.execute("DELETE FROM languages WHERE id = ?", (language_id,))

    async def move_up(self, language_id: int) -> bool:
        """Tilni ro'yxatda bir pog'ona yuqoriga ko'taradi."""
        rows = await self.list(only_active=False)
        ids = [r["id"] for r in rows]
        if language_id not in ids or ids.index(language_id) == 0:
            return False
        i = ids.index(language_id)
        ids[i - 1], ids[i] = ids[i], ids[i - 1]
        await self.db.transaction(
            [("UPDATE languages SET position = ? WHERE id = ?", (pos, lid)) for pos, lid in enumerate(ids, 1)]
        )
        return True

    async def tip(self, tip_id: int) -> dict | None:
        return await self.db.fetchone("SELECT * FROM tips WHERE id = ?", (tip_id,))

    async def quiz_count(self, language_id: int) -> int:
        return await self.db.fetchval(
            "SELECT COUNT(*) FROM quiz_questions WHERE language_id = ?", (language_id,)
        ) or 0

    async def get_section(self, language_id: int, section: str) -> str | None:
        return await self.db.fetchval(
            "SELECT content FROM language_sections WHERE language_id = ? AND section = ?",
            (language_id, section),
        )

    async def set_section(self, language_id: int, section: str, content: str) -> None:
        await self.db.execute(
            "INSERT INTO language_sections(language_id, section, content, updated_at) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(language_id, section) "
            "DO UPDATE SET content = excluded.content, updated_at = excluded.updated_at",
            (language_id, section, content, _now()),
        )

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        like = f"%{query.lower()}%"
        return await self.db.fetchall(
            """
            SELECT l.id AS language_id, l.name, l.emoji, s.section, s.content
            FROM language_sections s JOIN languages l ON l.id = s.language_id
            WHERE l.is_active = 1 AND (lower(s.content) LIKE ? OR lower(l.name) LIKE ?)
            ORDER BY l.position LIMIT ?
            """,
            (like, like, limit),
        )

    # ----- maslahatlar -----
    async def tips(self, language_id: int) -> list[dict]:
        return await self.db.fetchall(
            "SELECT * FROM tips WHERE language_id = ? ORDER BY id", (language_id,)
        )

    async def add_tip(self, language_id: int | None, text: str) -> int:
        return await self.db.insert(
            "INSERT INTO tips(language_id, text) VALUES (?, ?)", (language_id, text)
        )

    async def delete_tip(self, tip_id: int) -> None:
        await self.db.execute("DELETE FROM tips WHERE id = ?", (tip_id,))

    async def tip_of_the_day(self) -> dict | None:
        """Har kuni bitta, kun davomida o'zgarmaydigan maslahat."""
        total = await self.db.fetchval("SELECT COUNT(*) FROM tips") or 0
        if not total:
            return None
        offset = date.today().toordinal() % total
        return await self.db.fetchone(
            """
            SELECT t.*, l.name AS language_name, l.emoji
            FROM tips t LEFT JOIN languages l ON l.id = t.language_id
            ORDER BY t.id LIMIT 1 OFFSET ?
            """,
            (offset,),
        )


# ====================================================================
class QuizRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def add_question(
        self, language_id: int, question: str, options: list[str], correct: int, explanation: str = ""
    ) -> int:
        return await self.db.insert(
            "INSERT INTO quiz_questions(language_id, question, options, correct, explanation) "
            "VALUES (?, ?, ?, ?, ?)",
            (language_id, question, json.dumps(options, ensure_ascii=False), correct, explanation),
        )

    async def random_question(self, language_id: int | None = None) -> dict | None:
        if language_id:
            row = await self.db.fetchone(
                "SELECT * FROM quiz_questions WHERE language_id = ? ORDER BY RANDOM() LIMIT 1",
                (language_id,),
            )
        else:
            row = await self.db.fetchone("SELECT * FROM quiz_questions ORDER BY RANDOM() LIMIT 1")
        if row:
            row["options"] = json.loads(row["options"])
        return row

    async def count_by_language(self) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT l.id, l.name, l.emoji, COUNT(q.id) AS cnt
            FROM languages l JOIN quiz_questions q ON q.language_id = l.id
            WHERE l.is_active = 1 GROUP BY l.id ORDER BY l.position
            """
        )

    async def save_poll(self, poll_id: str, user_id: int, question_id: int, correct: int) -> None:
        await self.db.execute(
            "INSERT OR REPLACE INTO quiz_polls(poll_id, user_id, question_id, correct) VALUES (?, ?, ?, ?)",
            (poll_id, user_id, question_id, correct),
        )

    async def pop_poll(self, poll_id: str) -> dict | None:
        row = await self.db.fetchone("SELECT * FROM quiz_polls WHERE poll_id = ?", (poll_id,))
        if row:
            await self.db.execute("DELETE FROM quiz_polls WHERE poll_id = ?", (poll_id,))
        return row

    async def record_answer(self, user_id: int, is_correct: bool) -> None:
        await self.db.execute(
            "INSERT INTO quiz_scores(user_id, correct, total) VALUES (?, ?, 1) "
            "ON CONFLICT(user_id) DO UPDATE SET correct = correct + excluded.correct, total = total + 1",
            (user_id, int(is_correct)),
        )

    async def score(self, user_id: int) -> dict:
        row = await self.db.fetchone("SELECT * FROM quiz_scores WHERE user_id = ?", (user_id,))
        return row or {"user_id": user_id, "correct": 0, "total": 0}

    async def leaderboard(self, limit: int = 10) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT s.user_id, s.correct, s.total, u.full_name, u.username
            FROM quiz_scores s JOIN users u ON u.id = s.user_id
            WHERE u.is_banned = 0
            ORDER BY s.correct DESC, s.total ASC LIMIT ?
            """,
            (limit,),
        )

    async def rank(self, user_id: int) -> int | None:
        me = await self.score(user_id)
        if not me["total"]:
            return None
        better = await self.db.fetchval(
            "SELECT COUNT(*) FROM quiz_scores WHERE correct > ? OR (correct = ? AND total < ?)",
            (me["correct"], me["correct"], me["total"]),
        )
        return (better or 0) + 1

    async def cleanup_polls(self, older_than_hours: int = 48) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=older_than_hours)).strftime("%Y-%m-%d %H:%M:%S")
        await self.db.execute("DELETE FROM quiz_polls WHERE created_at < ?", (cutoff,))


# ====================================================================
class AIRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def used_today(self, user_id: int) -> int:
        return await self.db.fetchval(
            "SELECT count FROM ai_usage WHERE user_id = ? AND day = ?", (user_id, _today())
        ) or 0

    async def increment(self, user_id: int) -> None:
        await self.db.execute(
            "INSERT INTO ai_usage(user_id, day, count) VALUES (?, ?, 1) "
            "ON CONFLICT(user_id, day) DO UPDATE SET count = count + 1",
            (user_id, _today()),
        )

    async def history(self, user_id: int, limit: int) -> list[dict]:
        rows = await self.db.fetchall(
            "SELECT role, content FROM ai_messages WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )
        rows.reverse()
        # API birinchi xabar "user" bo'lishini talab qiladi
        while rows and rows[0]["role"] != "user":
            rows.pop(0)
        return rows

    async def add_exchange(self, user_id: int, question: str, answer: str) -> None:
        await self.db.executemany(
            "INSERT INTO ai_messages(user_id, role, content) VALUES (?, ?, ?)",
            [(user_id, "user", question), (user_id, "assistant", answer)],
        )
        # Har bir foydalanuvchi uchun faqat oxirgi 40 ta xabar saqlanadi
        await self.db.execute(
            "DELETE FROM ai_messages WHERE user_id = ? AND id NOT IN "
            "(SELECT id FROM ai_messages WHERE user_id = ? ORDER BY id DESC LIMIT 40)",
            (user_id, user_id),
        )

    async def clear_history(self, user_id: int) -> None:
        await self.db.execute("DELETE FROM ai_messages WHERE user_id = ?", (user_id,))

    async def total_today(self) -> int:
        return await self.db.fetchval(
            "SELECT COALESCE(SUM(count), 0) FROM ai_usage WHERE day = ?", (_today(),)
        ) or 0


# ====================================================================
class PhoneRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    # ----- brendlar -----
    async def brands(self) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT b.*, COUNT(m.id) AS models_count FROM phone_brands b
            LEFT JOIN phone_models m ON m.brand_id = b.id
            GROUP BY b.id ORDER BY b.position, b.name
            """
        )

    async def brand(self, brand_id: int) -> dict | None:
        return await self.db.fetchone("SELECT * FROM phone_brands WHERE id = ?", (brand_id,))

    async def get_or_create_brand(self, name: str) -> int:
        name = name.strip()
        row = await self.db.fetchone(
            "SELECT id FROM phone_brands WHERE lower(name) = lower(?)", (name,)
        )
        if row:
            return row["id"]
        position = (await self.db.fetchval("SELECT COALESCE(MAX(position), 0) FROM phone_brands")) + 1
        return await self.db.insert(
            "INSERT INTO phone_brands(name, position) VALUES (?, ?)", (name, position)
        )

    async def delete_brand(self, brand_id: int) -> None:
        await self.db.execute("DELETE FROM phone_brands WHERE id = ?", (brand_id,))

    # ----- modellar -----
    async def models(self, brand_id: int) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT m.*, COUNT(v.id) AS variants_count FROM phone_models m
            LEFT JOIN phone_variants v ON v.model_id = m.id
            WHERE m.brand_id = ? GROUP BY m.id
            ORDER BY COALESCE(m.release_year, 0) DESC, m.position, m.id
            """,
            (brand_id,),
        )

    async def model(self, model_id: int) -> dict | None:
        return await self.db.fetchone(
            "SELECT m.*, b.name AS brand_name FROM phone_models m "
            "JOIN phone_brands b ON b.id = m.brand_id WHERE m.id = ?",
            (model_id,),
        )

    async def get_or_create_model(self, brand_id: int, name: str, release_year: int | None = None) -> int:
        name = name.strip()
        row = await self.db.fetchone(
            "SELECT id FROM phone_models WHERE brand_id = ? AND lower(name) = lower(?)",
            (brand_id, name),
        )
        if row:
            if release_year:
                await self.db.execute(
                    "UPDATE phone_models SET release_year = ? WHERE id = ?", (release_year, row["id"])
                )
            return row["id"]
        return await self.db.insert(
            "INSERT INTO phone_models(brand_id, name, release_year) VALUES (?, ?, ?)",
            (brand_id, name, release_year),
        )

    async def delete_model(self, model_id: int) -> None:
        await self.db.execute("DELETE FROM phone_models WHERE id = ?", (model_id,))

    async def search_models(self, query: str, limit: int = 15) -> list[dict]:
        words = [w for w in query.lower().split() if w]
        if not words:
            return []
        conds = " AND ".join("lower(b.name || ' ' || m.name) LIKE ?" for _ in words)
        return await self.db.fetchall(
            f"""
            SELECT m.id, m.name, b.name AS brand_name FROM phone_models m
            JOIN phone_brands b ON b.id = m.brand_id
            WHERE {conds}
            ORDER BY COALESCE(m.release_year, 0) DESC LIMIT ?
            """,
            (*[f"%{w}%" for w in words], limit),
        )

    # ----- variantlar (xotira + narx) -----
    async def variants(self, model_id: int) -> list[dict]:
        rows = await self.db.fetchall(
            "SELECT * FROM phone_variants WHERE model_id = ?", (model_id,)
        )
        return sorted(rows, key=lambda r: _storage_sort_key(r["storage"]))

    async def variant(self, variant_id: int) -> dict | None:
        return await self.db.fetchone(
            """
            SELECT v.*, m.name AS model_name, m.release_year, b.name AS brand_name, b.id AS brand_id
            FROM phone_variants v
            JOIN phone_models m ON m.id = v.model_id
            JOIN phone_brands b ON b.id = m.brand_id
            WHERE v.id = ?
            """,
            (variant_id,),
        )

    async def upsert_variant(self, model_id: int, storage: str, base_price: int) -> int:
        storage = normalize_storage(storage)
        await self.db.execute(
            "INSERT INTO phone_variants(model_id, storage, base_price, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(model_id, storage) DO UPDATE SET base_price = excluded.base_price, "
            "updated_at = excluded.updated_at",
            (model_id, storage, int(base_price), _now()),
        )
        return await self.db.fetchval(
            "SELECT id FROM phone_variants WHERE model_id = ? AND storage = ?", (model_id, storage)
        )

    async def set_variant_price(self, variant_id: int, base_price: int) -> None:
        await self.db.execute(
            "UPDATE phone_variants SET base_price = ?, updated_at = ? WHERE id = ?",
            (int(base_price), _now(), variant_id),
        )

    async def delete_variant(self, variant_id: int) -> None:
        await self.db.execute("DELETE FROM phone_variants WHERE id = ?", (variant_id,))

    async def export_rows(self) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT b.name AS brand, m.name AS model, m.release_year AS year,
                   v.storage, v.base_price, v.updated_at
            FROM phone_variants v
            JOIN phone_models m ON m.id = v.model_id
            JOIN phone_brands b ON b.id = m.brand_id
            ORDER BY b.position, b.name, m.release_year DESC, m.name, v.storage
            """
        )

    async def counts(self) -> dict:
        return {
            "brands": await self.db.fetchval("SELECT COUNT(*) FROM phone_brands") or 0,
            "models": await self.db.fetchval("SELECT COUNT(*) FROM phone_models") or 0,
            "variants": await self.db.fetchval("SELECT COUNT(*) FROM phone_variants") or 0,
        }

    # ----- foydalanuvchi xabar bergan narxlar -----
    async def add_report(self, variant_id: int, user_id: int, condition: str, price: int) -> int:
        return await self.db.insert(
            "INSERT INTO price_reports(variant_id, user_id, condition, price) VALUES (?, ?, ?, ?)",
            (variant_id, user_id, condition, price),
        )

    async def user_reports_today(self, user_id: int) -> int:
        return await self.db.fetchval(
            "SELECT COUNT(*) FROM price_reports WHERE user_id = ? AND date(created_at) = date('now')",
            (user_id,),
        ) or 0

    async def pending_reports(self, limit: int = 1) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT r.*, v.storage, v.base_price, m.name AS model_name, b.name AS brand_name
            FROM price_reports r
            JOIN phone_variants v ON v.id = r.variant_id
            JOIN phone_models m ON m.id = v.model_id
            JOIN phone_brands b ON b.id = m.brand_id
            WHERE r.status = 'pending' ORDER BY r.id LIMIT ?
            """,
            (limit,),
        )

    async def pending_count(self) -> int:
        return await self.db.fetchval(
            "SELECT COUNT(*) FROM price_reports WHERE status = 'pending'"
        ) or 0

    async def set_report_status(self, report_id: int, status: str) -> None:
        await self.db.execute(
            "UPDATE price_reports SET status = ? WHERE id = ?", (status, report_id)
        )

    async def approved_reports(self, variant_id: int, days: int = 60) -> list[dict]:
        return await self.db.fetchall(
            "SELECT condition, price FROM price_reports WHERE variant_id = ? AND status = 'approved' "
            "AND created_at >= datetime('now', ?)",
            (variant_id, f"-{int(days)} days"),
        )


# ====================================================================
class StatsRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def log(self, user_id: int | None, kind: str, ref: Any = None) -> None:
        await self.db.execute(
            "INSERT INTO events(user_id, kind, ref) VALUES (?, ?, ?)",
            (user_id, kind, None if ref is None else str(ref)),
        )

    async def overview(self) -> dict:
        q = self.db.fetchval
        return {
            "users_total": await q("SELECT COUNT(*) FROM users") or 0,
            "users_today": await q("SELECT COUNT(*) FROM users WHERE date(created_at) = date('now')") or 0,
            "users_week": await q("SELECT COUNT(*) FROM users WHERE created_at >= datetime('now','-7 days')") or 0,
            "active_today": await q("SELECT COUNT(*) FROM users WHERE date(last_seen) = date('now')") or 0,
            "active_week": await q("SELECT COUNT(*) FROM users WHERE last_seen >= datetime('now','-7 days')") or 0,
            "banned": await q("SELECT COUNT(*) FROM users WHERE is_banned = 1") or 0,
            "premium": await q("SELECT COUNT(*) FROM users WHERE is_premium = 1") or 0,
            "ai_today": await q("SELECT COUNT(*) FROM events WHERE kind='ai_question' AND date(created_at)=date('now')") or 0,
            "ai_total": await q("SELECT COUNT(*) FROM events WHERE kind='ai_question'") or 0,
            "price_today": await q("SELECT COUNT(*) FROM events WHERE kind='price_check' AND date(created_at)=date('now')") or 0,
            "price_total": await q("SELECT COUNT(*) FROM events WHERE kind='price_check'") or 0,
            "quiz_total": await q("SELECT COALESCE(SUM(total),0) FROM quiz_scores") or 0,
        }

    async def top_languages(self, limit: int = 5) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT l.name, l.emoji, COUNT(*) AS cnt FROM events e
            JOIN languages l ON CAST(e.ref AS INTEGER) = l.id
            WHERE e.kind = 'lang_view' GROUP BY l.id ORDER BY cnt DESC LIMIT ?
            """,
            (limit,),
        )

    async def top_phones(self, limit: int = 5) -> list[dict]:
        return await self.db.fetchall(
            """
            SELECT b.name AS brand, m.name AS model, COUNT(*) AS cnt FROM events e
            JOIN phone_variants v ON CAST(e.ref AS INTEGER) = v.id
            JOIN phone_models m ON m.id = v.model_id
            JOIN phone_brands b ON b.id = m.brand_id
            WHERE e.kind = 'price_check' GROUP BY m.id ORDER BY cnt DESC LIMIT ?
            """,
            (limit,),
        )


# ====================================================================
def normalize_storage(raw: str) -> str:
    """'128 gb' -> '128GB', '1tb' -> '1TB', '8/256' -> '8/256GB'."""
    s = raw.strip().upper().replace(" ", "").replace("ГБ", "GB").replace("ТБ", "TB")
    if s.replace("/", "").isdigit():
        s += "GB"
    return s


def _storage_sort_key(storage: str) -> tuple[float, str]:
    s = storage.upper()
    main = s.split("/")[-1]
    digits = "".join(ch for ch in main if ch.isdigit() or ch == ".")
    try:
        value = float(digits)
    except ValueError:
        return (float("inf"), s)
    if "TB" in main:
        value *= 1024
    return (value, s)


class Repos:
    """Barcha repozitoriylar bitta joyda."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.settings = SettingsRepo(db)
        self.users = UserRepo(db)
        self.languages = LanguageRepo(db)
        self.quiz = QuizRepo(db)
        self.ai = AIRepo(db)
        self.phones = PhoneRepo(db)
        self.stats = StatsRepo(db)
