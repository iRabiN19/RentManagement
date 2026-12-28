"""Practice exercises for Phase 2: functions, dataclasses and errors.

Run from the repository root:  python lessons/phase2/practice.py
"""

from dataclasses import dataclass
from decimal import Decimal


# Exercise 1 - format_money
# Print whole rupees without decimals and others with two decimals.
def format_money(amount: Decimal) -> str:
    if amount == amount.to_integral_value():
        return f"Rs {int(amount):,}"
    return f"Rs {amount:,.2f}"


# Exercise 2 - month_balance
# Return billed - discounts - paid, all Decimal.
def month_balance(billed: Decimal, discounts: Decimal, paid: Decimal) -> Decimal:
    return billed - discounts - paid


# Exercise 3 - check_allocation; raises ValueError for bad amounts
def check_allocation(amount: Decimal, balance: Decimal) -> None:
    if amount <= 0:
        raise ValueError("amount must be positive")
    if amount > balance:
        raise ValueError("amount exceeds balance")
    return None


# Exercise 4 - Payment dataclass: amount, optional note, is_blank_note()
@dataclass
class Payment:
    amount: Decimal
    note: str = ""

    def is_blank_note(self) -> bool:
        return self.note.strip() == ""


# Exercise 5 - catch the error from exercise 3
if __name__ == "__main__":
    print(format_money(Decimal("10550")))
    print(format_money(Decimal("10550.5")))
    print(month_balance(Decimal("10550"), Decimal("500"), Decimal("10000")))
    print(check_allocation(Decimal("3000"), Decimal("5000")))
    print(Payment(Decimal("5000")).is_blank_note())
    print(Payment(Decimal("5000"), "cash").is_blank_note())
    try:
        check_allocation(Decimal("6000"), Decimal("5000"))
    except ValueError as error:
        print("Cannot allocate payment:", error)
