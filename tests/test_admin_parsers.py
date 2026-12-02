"""Admin kiritish formatlarini tekshirish (aiogram o'rnatilgan bo'lishi kerak)."""
import pytest

pytest.importorskip("aiogram")

from app.handlers.admin.content import _parse_name, parse_quiz  # noqa: E402
from app.handlers.admin.phones import parse_phone_lines  # noqa: E402


def test_parse_quiz_ok():
    q = parse_quiz("Savol?\n+ ha\n- yo'q\n- balki\n? izoh")
    assert q == ("Savol?", ["ha", "yo'q", "balki"], 0, "izoh")


@pytest.mark.parametrize("text", ["Savol?\n- a\n- b", "Savol?\n+ a\n+ b", "+ a\n- b", "Savol?\n+ a"])
def test_parse_quiz_errors(text):
    assert isinstance(parse_quiz(text), str)


def test_parse_phone_lines():
    rows, errors = parse_phone_lines("Apple | iPhone 16 | 2024 | 128 gb | 8.5 mln\nbad line\nX | Y | | 1tb | 10")
    assert rows == [("Apple", "iPhone 16", 2024, "128GB", 8_500_000)]
    assert len(errors) == 2


def test_parse_name():
    assert _parse_name("🦫 Elixir") == ("🦫", "Elixir")
    assert _parse_name("Elixir") == ("💻", "Elixir")
