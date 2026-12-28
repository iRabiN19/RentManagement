"""Pure business rules for bills, balances, status and payments."""

from decimal import Decimal

from rentcore.errors import RuleViolation
from rentcore.money import to_money


def _decimal(value: Decimal | int | str) -> Decimal:
    """Convert a money input to Decimal; refuse floats."""
    if isinstance(value, float):
        raise RuleViolation("float_money_not_allowed")
    return Decimal(value)


def electricity_amount(
    previous: Decimal | int,
    new: Decimal | int,
    rate: Decimal | int | str,
) -> Decimal:
    """Return (new - previous) * rate as money; raise if the reading went down."""
    units = _decimal(new) - _decimal(previous)
    if units < 0:
        raise RuleViolation("new_reading_lower", previous=str(previous), new=str(new))
    return to_money(units * _decimal(rate))


def bill_total(
    rent: Decimal | int | str,
    electricity: Decimal | int | str,
    water: Decimal | int | str,
    waste: Decimal | int | str,
    opening_applied: Decimal | int | str = Decimal("0"),
) -> Decimal:
    """Return rent + electricity + water + waste + opening_applied as money."""
    total = (
        _decimal(rent)
        + _decimal(electricity)
        + _decimal(water)
        + _decimal(waste)
        + _decimal(opening_applied)
    )
    return to_money(total)


def month_balance(
    rent: Decimal | int | str,
    electricity: Decimal | int | str,
    water: Decimal | int | str,
    waste: Decimal | int | str,
    opening_applied: Decimal | int | str,
    discounts: Decimal | int | str,
    paid: Decimal | int | str,
) -> Decimal:
    """Return the bill total minus discounts minus payments, as money."""
    total = bill_total(rent, electricity, water, waste, opening_applied)
    return to_money(total - _decimal(discounts) - _decimal(paid))


def month_status(
    billed: Decimal | int | str,
    discounts: Decimal | int | str,
    paid: Decimal | int | str,
    is_overdue: bool,
) -> str:
    """Return 'paid', 'overdue', 'partly_paid' or 'unpaid' in that order."""
    balance = _decimal(billed) - _decimal(discounts) - _decimal(paid)
    if balance < 0:
        raise RuleViolation("negative_balance")
    if balance == 0:
        return "paid"
    if is_overdue:
        return "overdue"
    if _decimal(paid) > 0:
        return "partly_paid"
    return "unpaid"


def check_allocation(
    amount: Decimal | int | str,
    balance: Decimal | int | str,
) -> None:
    """Raise if a payment allocation is not positive or exceeds the month balance."""
    amount_value = _decimal(amount)
    balance_value = _decimal(balance)
    if amount_value <= 0:
        raise RuleViolation("allocation_not_positive")
    if amount_value > balance_value:
        raise RuleViolation(
            "allocation_exceeds_balance",
            amount=str(amount_value),
            balance=str(balance_value),
        )
    return None
