"""Worked answers for the five Phase 2 practice exercises.

Run from the repository root:  python lessons/phase2/answers.py
"""

from dataclasses import dataclass
from decimal import Decimal


# Exercise 1 - format_money
def format_money(amount: Decimal) -> str:
    if amount == amount.to_integral_value():
        return f"Rs {int(amount):,}"
    return f"Rs {amount:,.2f}"


print(format_money(Decimal("10550")))
print(format_money(Decimal("10550.5")))


# Exercise 2 - month_balance
def month_balance(billed: Decimal, discounts: Decimal, paid: Decimal) -> Decimal:
    return billed - discounts - paid


print(month_balance(Decimal("10550"), Decimal("500"), Decimal("10000")))


# Exercise 3 - check_allocation
def check_allocation(amount: Decimal, balance: Decimal) -> None:
    if amount <= 0:
        raise ValueError("amount must be positive")
    if amount > balance:
        raise ValueError("amount exceeds balance")
    return None


print(check_allocation(Decimal("3000"), Decimal("5000")))


# Exercise 4 - Payment dataclass
@dataclass
class Payment:
    amount: Decimal
    note: str = ""

    def is_blank_note(self) -> bool:
        return self.note.strip() == ""


print(Payment(Decimal("5000")).is_blank_note())
print(Payment(Decimal("5000"), "cash").is_blank_note())


# Exercise 5 - catch the error from exercise 3
try:
    check_allocation(Decimal("6000"), Decimal("5000"))
except ValueError as error:
    print("Cannot allocate payment:", error)
