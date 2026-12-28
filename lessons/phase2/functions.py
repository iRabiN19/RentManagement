"""Functions lesson: parameters, defaults, return values and scope.

Run from the repository root:  python lessons/phase2/functions.py
"""

from decimal import Decimal

RATE = Decimal("15")


def electricity_amount(previous: int, new: int, rate: Decimal = RATE) -> Decimal:
    """Return (new - previous) * rate. Raise ValueError if the reading went down."""
    units = new - previous
    if units < 0:
        raise ValueError("New reading cannot be lower than the previous reading")
    return Decimal(units) * rate


def format_money(amount: Decimal) -> str:
    if amount == amount.to_integral_value():
        return f"Rs {int(amount):,}"
    return f"Rs {amount:,.2f}"


def scope_demo() -> str:
    message = "local inside scope_demo"  # exists only while this function runs
    return message


print(electricity_amount(1200, 1250))
print(electricity_amount(previous=1200, new=1250, rate=Decimal("16")))
print(format_money(Decimal("10550")))
print(format_money(Decimal("10550.5")))
print(scope_demo())
