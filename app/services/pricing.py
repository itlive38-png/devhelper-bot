"""Telefon narxini baholash mantiqi.

Bazaviy narx = ishlatilgan, "ideal" holatdagi telefonning bozordagi o'rtacha narxi.
Yakuniy narx = bazaviy narx × holat × batareya × komplekt × ta'mir koeffitsiyentlari.

Agar foydalanuvchilar shu model uchun yetarlicha (admin tasdiqlagan) haqiqiy
sotuv narxlarini yuborgan bo'lsa, ular ham hisobga qo'shiladi.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from app.utils.text import round_price

CONDITIONS: dict[str, str] = {
    "new": "✨ Yangi (ochilmagan)",
    "ideal": "💎 Ideal (tirnalmagan)",
    "good": "👍 Yaxshi (mayda izlar)",
    "fair": "🙂 O'rtacha (sezilarli izlar)",
    "poor": "🔧 Yomon (singan/nosoz joyi bor)",
}
BATTERY: dict[str, str] = {
    "high": "🔋 Yaxshi (90%+ / kun bo'yi yetadi)",
    "mid": "🪫 O'rtacha (80–89%)",
    "low": "⚠️ Yomon (80% dan past / tez tugaydi)",
}
BOX: dict[str, str] = {"yes": "📦 Quti va hujjat bor", "no": "❌ Quti/hujjat yo'q"}
REPAIRED: dict[str, str] = {"no": "✅ Ta'mirlanmagan, original", "yes": "🛠 Ta'mirlangan / detal almashgan"}

FACTOR_GROUPS: dict[str, tuple[str, dict[str, str]]] = {
    "condition": ("Holati", CONDITIONS),
    "battery": ("Batareya", BATTERY),
    "box": ("Komplekt", BOX),
    "repaired": ("Ta'mir", REPAIRED),
}

MIN_REPORTS = 3          # kamida shuncha tasdiqlangan xabar bo'lsa hisobga olinadi
MAX_REPORT_WEIGHT = 0.5  # foydalanuvchi narxlarining maksimal ulushi


@dataclass
class PriceAnswers:
    condition: str
    battery: str = "high"
    box: str = "yes"
    repaired: str = "no"

    @classmethod
    def new_device(cls) -> PriceAnswers:
        return cls(condition="new", battery="high", box="yes", repaired="no")


@dataclass
class PriceResult:
    low: int
    high: int
    mid: int
    multiplier: float
    base_used: int
    reports_used: int


def multiplier(answers: PriceAnswers, factors: dict[str, dict[str, float]]) -> float:
    m = factors["condition"].get(answers.condition, 1.0)
    if answers.condition != "new":
        m *= factors["battery"].get(answers.battery, 1.0)
        m *= factors["box"].get(answers.box, 1.0)
        m *= factors["repaired"].get(answers.repaired, 1.0)
    return m


def blended_base(
    base_price: int,
    reports: list[dict],
    factors: dict[str, dict[str, float]],
) -> tuple[int, int]:
    """Admin narxi va foydalanuvchi xabarlarini aralashtiradi. (narx, ishlatilgan xabarlar soni)."""
    normalized: list[float] = []
    for r in reports:
        f = factors["condition"].get(r.get("condition", ""), 0)
        if f > 0 and r.get("price", 0) > 0:
            normalized.append(r["price"] / f)  # "ideal" holatga keltiramiz
    if len(normalized) < MIN_REPORTS:
        return base_price, 0

    med = median(normalized)
    # Haddan tashqari farq qiluvchi (ehtimol noto'g'ri) xabarlarni chiqarib tashlaymiz
    clean = [v for v in normalized if 0.6 * med <= v <= 1.4 * med]
    if len(clean) < MIN_REPORTS:
        return base_price, 0

    weight = min(MAX_REPORT_WEIGHT, len(clean) / 20)
    return int(base_price * (1 - weight) + median(clean) * weight), len(clean)


def estimate(
    base_price: int,
    answers: PriceAnswers,
    factors: dict[str, dict[str, float]],
    spread: float = 0.06,
    reports: list[dict] | None = None,
) -> PriceResult:
    base, used = blended_base(base_price, reports or [], factors)
    m = multiplier(answers, factors)
    mid = base * m
    step = 10_000 if mid < 1_000_000 else 50_000
    return PriceResult(
        low=round_price(mid * (1 - spread), step),
        high=round_price(mid * (1 + spread), step),
        mid=round_price(mid, step),
        multiplier=m,
        base_used=base,
        reports_used=used,
    )
