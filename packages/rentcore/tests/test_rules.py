"""Tests for rentcore.rules."""

from decimal import Decimal

import pytest

from rentcore.errors import RuleViolation
from rentcore.rules import (
    bill_total,
    check_allocation,
    electricity_amount,
    month_balance,
    month_status,
)


def test_electricity_basic():
    assert electricity_amount(1200, 1250, 15) == Decimal("750.00")


def test_electricity_keyword_use():
    assert electricity_amount(previous=1200, new=1250, rate=15) == Decimal("750.00")


def test_electricity_rate_16():
    assert electricity_amount(1200, 1250, 16) == Decimal("800.00")


def test_electricity_zero_units():
    assert electricity_amount(1200, 1200, 15) == Decimal("0.00")


def test_electricity_lower_reading_raises():
    with pytest.raises(RuleViolation) as caught:
        electricity_amount(1200, 1190, 15)
    assert caught.value.code == "new_reading_lower"
    assert caught.value.params == {"previous": "1200", "new": "1190"}


def test_electricity_accepts_int_str_decimal():
    first = electricity_amount(1200, 1250, 15)
    second = electricity_amount("1200", "1250", "15")
    third = electricity_amount(Decimal("1200"), Decimal("1250"), Decimal("15"))
    assert first == second == third == Decimal("750.00")


def test_electricity_float_refused():
    with pytest.raises(RuleViolation) as caught:
        electricity_amount(1200, 1250, 15.0)
    assert caught.value.code == "float_money_not_allowed"


def test_bill_total_sita():
    assert bill_total(9000, 750, 500, 300) == Decimal("10550.00")


def test_bill_total_with_opening_applied():
    assert bill_total(9000, 750, 500, 300, opening_applied=-500) == Decimal("10050.00")


def test_month_balance_negative_result_returned():
    result = month_balance(9000, 750, 500, 300, 0, 1000, 10000)
    assert result == Decimal("-450.00")


def test_month_status_paid():
    assert month_status(10550, 0, 10550, False) == "paid"


def test_month_status_partly_paid():
    assert month_status(10550, 0, 10000, False) == "partly_paid"


def test_month_status_unpaid():
    assert month_status(10550, 0, 0, False) == "unpaid"


def test_month_status_overdue():
    assert month_status(10550, 0, 5000, True) == "overdue"


def test_month_status_overdue_wins_over_partly_paid():
    assert month_status(10550, 0, 10000, True) == "overdue"


def test_month_status_negative_balance_raises():
    with pytest.raises(RuleViolation) as caught:
        month_status(10550, 0, 10551, False)
    assert caught.value.code == "negative_balance"


def test_month_status_exact_balance_with_discount_is_paid():
    assert month_status(10550, 550, 10000, True) == "paid"


def test_check_allocation_equal_balance_ok():
    assert check_allocation(Decimal("5000"), Decimal("5000")) is None


def test_check_allocation_one_paisa_over_raises():
    with pytest.raises(RuleViolation) as caught:
        check_allocation(Decimal("5000.01"), Decimal("5000"))
    assert caught.value.code == "allocation_exceeds_balance"
    assert caught.value.params == {"amount": "5000.01", "balance": "5000"}


@pytest.mark.parametrize("amount", [0, -1, Decimal("0"), Decimal("-0.01")])
def test_check_allocation_not_positive_raises(amount):
    with pytest.raises(RuleViolation) as caught:
        check_allocation(amount, Decimal("5000"))
    assert caught.value.code == "allocation_not_positive"


def test_check_allocation_accepts_int_str_decimal():
    assert check_allocation(3000, 5000) is None
    assert check_allocation("3000", "5000") is None
    assert check_allocation(Decimal("3000"), Decimal("5000")) is None


def test_check_allocation_float_refused():
    with pytest.raises(RuleViolation) as caught:
        check_allocation(3000.0, 5000)
    assert caught.value.code == "float_money_not_allowed"
