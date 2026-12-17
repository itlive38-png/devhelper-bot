"""Bot mantiqiy qismlari uchun testlar: pytest tests/"""
import asyncio
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app.data.seeder import seed_all
from app.database import Database, Repos
from app.database.repos import DEFAULT_PRICE_FACTORS as F
from app.services.excel import export_prices, import_prices
from app.services.pricing import PriceAnswers, estimate
from app.utils.markdown import md_to_tg_messages
from app.utils.text import first_paragraph, is_balanced_html, parse_price_with_currency, split_message


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def repos():
    async def make():
        db = Database(":memory:")
        await db.connect()
        r = Repos(db)
        await r.settings.init_defaults()
        await seed_all(r)
        return r
    return run(make())


# ---------------------------------------------------------------- narx
def test_estimate_condition_order():
    prices = [estimate(5_000_000, PriceAnswers(c), F).mid for c in ["new", "ideal", "good", "fair", "poor"]]
    assert prices == sorted(prices, reverse=True)


def test_new_device_ignores_other_answers():
    a = estimate(5_000_000, PriceAnswers.new_device(), F)
    b = estimate(5_000_000, PriceAnswers("new", "low", "no", "yes"), F)
    assert a.mid == b.mid == 6_250_000


def test_range_contains_mid():
    r = estimate(4_321_000, PriceAnswers("good", "mid", "no", "yes"), F, spread=0.06)
    assert r.low < r.mid < r.high


def test_reports_need_minimum_and_ignore_outliers():
    few = [{"condition": "ideal", "price": 9_000_000}] * 2
    assert estimate(5_000_000, PriceAnswers("ideal"), F, reports=few).reports_used == 0
    many = [{"condition": "ideal", "price": 5_600_000}] * 5 + [{"condition": "ideal", "price": 50_000}]
    r = estimate(5_000_000, PriceAnswers("ideal"), F, reports=many)
    assert r.reports_used == 5
    assert 5_000_000 < r.base_used < 5_600_000


# ---------------------------------------------------------------- matn
@pytest.mark.parametrize("raw,expected", [
    ("5 150 000", (5_150_000, "uzs")),
    ("5.15 mln", (5_150_000, "uzs")),
    ("5,2 mln", (5_200_000, "uzs")),
    ("4500 ming", (4_500_000, "uzs")),
    ("$400", (400, "usd")),
    ("abc", (None, "uzs")),
])
def test_parse_price(raw, expected):
    assert parse_price_with_currency(raw) == expected


def test_markdown_escapes_and_formats():
    out = md_to_tg_messages("# T\n**b** `a<b`\n```python\nif a < b:\n    pass\n```")
    assert len(out) == 1
    html = out[0]
    assert "<b>T</b>" in html and "<code>a&lt;b</code>" in html
    assert '<pre><code class="language-python">if a &lt; b:' in html
    assert is_balanced_html(html)


def test_markdown_long_code_is_split_safely():
    parts = md_to_tg_messages("```py\n" + "x = 1\n" * 3000 + "```")
    assert len(parts) > 1
    assert all(len(p) <= 4096 and is_balanced_html(p) for p in parts)


def test_split_message():
    parts = split_message("a\n" * 5000, 4096)
    assert all(len(p) <= 4096 for p in parts)


def test_first_paragraph_skips_broken_html():
    assert first_paragraph("<b>ok</b>\n\nrest") == "<b>ok</b>"
    assert first_paragraph("<pre>code\n\nmore</pre>") == ""


# ---------------------------------------------------------------- baza va seed
def test_seed(repos):
    counts = run(repos.phones.counts())
    assert counts["brands"] >= 10 and counts["variants"] > 100
    assert len(run(repos.languages.list())) == 14
    assert run(repos.languages.tip_of_the_day()) is not None


def test_seed_sections_are_valid_html(repos):
    for lang in run(repos.languages.list()):
        for section in ["about", "capabilities", "examples", "roadmap", "resources"]:
            content = run(repos.languages.get_section(lang["id"], section))
            assert content and is_balanced_html(content), (lang["name"], section)
            assert len(content) < 3900


def test_search(repos):
    assert run(repos.languages.search("django"))
    assert run(repos.phones.search_models("iphone 13"))


def test_ai_limits_and_history(repos):
    async def go():
        await repos.users.upsert(1, "A", None)
        for i in range(3):
            await repos.ai.increment(1)
            await repos.ai.add_exchange(1, f"q{i}", f"a{i}")
        assert await repos.ai.used_today(1) == 3
        hist = await repos.ai.history(1, 3)
        assert hist[0]["role"] == "user"  # API talabi
    run(go())


def test_quiz_flow(repos):
    async def go():
        await repos.users.upsert(7, "Q", None)
        q = await repos.quiz.random_question()
        await repos.quiz.save_poll("p1", 7, q["id"], q["correct"])
        rec = await repos.quiz.pop_poll("p1")
        await repos.quiz.record_answer(7, True)
        assert rec and (await repos.quiz.score(7))["correct"] == 1
        assert await repos.quiz.rank(7) == 1
    run(go())


def test_move_up(repos):
    langs = run(repos.languages.list())
    assert run(repos.languages.move_up(langs[1]["id"]))
    assert run(repos.languages.list())[0]["id"] == langs[1]["id"]


# ---------------------------------------------------------------- excel
def test_excel_roundtrip(repos):
    data = export_prices(run(repos.phones.export_rows()))
    wb = load_workbook(BytesIO(data))
    ws = wb["Narxlar"]
    ws.append(["NewBrand", "X1", 2026, "8/256", "3.2 mln"])
    ws.append(["", "bad", None, "", 1])
    buf = BytesIO()
    wb.save(buf)
    res = import_prices(buf.getvalue())
    assert any(r.brand == "NewBrand" and r.storage == "8/256GB" and r.price == 3_200_000 for r in res.rows)
    assert len(res.errors) == 1


# ---------------------------------------------------------------- AI provayder tanlash
def test_ai_provider_selection():
    from app.config import Config

    assert Config(bot_token="x").ai_provider == ""
    assert Config(bot_token="x", gemini_api_key="g").ai_provider == "gemini"
    assert Config(bot_token="x", anthropic_api_key="a").ai_provider == "anthropic"
    both = dict(bot_token="x", gemini_api_key="g", anthropic_api_key="a")
    assert Config(**both).ai_provider == "gemini"
    assert Config(**both, ai_provider_raw="anthropic").ai_provider == "anthropic"
    assert Config(bot_token="x", anthropic_api_key="a", ai_provider_raw="gemini").ai_provider == "anthropic"


def test_placeholder_values_are_ignored(monkeypatch):
    from app.config import load_config

    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.setenv("GEMINI_API_KEY", "BU_YERGA_KIRITING")
    monkeypatch.setenv("ADMIN_IDS", "BU_YERGA_KIRITING")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    cfg = load_config()
    assert cfg.gemini_api_key == "" and cfg.admin_ids == [] and not cfg.ai_available

    monkeypatch.setenv("BOT_TOKEN", "BU_YERGA_KIRITING")
    with pytest.raises(RuntimeError):
        load_config()


def test_ai_provider_order():
    from app.config import Config

    cfg = Config(bot_token="x", gemini_api_key="g", groq_api_key="q", openrouter_api_key="o", anthropic_api_key="a")
    assert cfg.ai_providers == ["gemini", "groq", "openrouter", "anthropic"]
    cfg = Config(bot_token="x", gemini_api_key="g", groq_api_key="q", ai_provider_raw="groq")
    assert cfg.ai_providers == ["groq", "gemini"]
    assert Config(bot_token="x", openrouter_api_key="o").ai_provider == "openrouter"
