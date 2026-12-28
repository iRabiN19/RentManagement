"""Tests for rentcore.money."""

from decimal import Decimal

import pytest

from rentcore.errors import RuleViolation
from rentcore.money import format_money, to_money


@pytest.mark.parametrize(
    "amount,expected",
    [(Decimal("9000"), "Rs 9,000"), (Decimal("0"), "Rs 0")],
)
def test_whole_rupees(amount, expected):
    assert format_money(amount) == expected


@pytest.mark.parametrize(
    "amount,expected",
    [
        (Decimal("999"), "Rs 999"),
        (Decimal("1000"), "Rs 1,000"),
        (Decimal("12345"), "Rs 12,345"),
        (Decimal("99999"), "Rs 99,999"),
        (Decimal("100000"), "Rs 1,00,000"),
        (Decimal("123456"), "Rs 1,23,456"),
        (Decimal("1234567"), "Rs 12,34,567"),
        (Decimal("1250000"), "Rs 12,50,000"),
        (Decimal("12500000"), "Rs 1,25,00,000"),
    ],
)
def test_nepali_lakh_grouping(amount, expected):
    assert format_money(amount) == expected


@pytest.mark.parametrize(
    "amount,expected",
    [
        (Decimal("12500.5"), "Rs 12,500.50"),
        (Decimal("12500.556"), "Rs 12,500.56"),
        (Decimal("1250000.5"), "Rs 12,50,000.50"),
    ],
)
def test_paisa(amount, expected):
    assert format_money(amount) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [("10.005", Decimal("10.01")), ("10.004", Decimal("10.00")), ("-10.005", Decimal("-10.01"))],
)
def test_rounding_is_half_up(raw, expected):
    assert to_money(raw) == expected


def test_format_rounds_half_up():
    assert format_money(Decimal("10.005")) == "Rs 10.01"


@pytest.mark.parametrize(
    "amount,expected",
    [
        (Decimal("-500"), "-Rs 500"),
        (Decimal("-12500.5"), "-Rs 12,500.50"),
        (Decimal("-1250000"), "-Rs 12,50,000"),
    ],
)
def test_negatives(amount, expected):
    assert format_money(amount) == expected


@pytest.mark.parametrize(
    "amount,lang,expected",
    [
        (Decimal("9000"), "ne", "रु. 9,000"),
        (Decimal("1250000"), "ne", "रु. 12,50,000"),
        (Decimal("9000"), "fr", "Rs 9,000"),
    ],
)
def test_nepali_and_fallback(amount, lang, expected):
    assert format_money(amount, lang) == expected


@pytest.mark.parametrize("func", [to_money, format_money])
def test_float_refused(func):
    with pytest.raises(RuleViolation) as caught:
        func(0.1)
    assert caught.value.code == "float_money_not_allowed"
