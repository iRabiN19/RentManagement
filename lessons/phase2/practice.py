"""Practice exercises for Phase 2: functions, dataclasses and errors.

Run from the repository root:  python lessons/phase2/practice.py
"""

from dataclasses import dataclass
from decimal import Decimal


# Exercise 1 - format_money
# Print whole rupees without decimals and others with two decimals.
def format_money(amount: Decimal) -> str:
    # TODO: return "Rs 10,550" for whole amounts and "Rs 10,550.50" otherwise.
    return "TODO: exercise 1"


# Exercise 2 - month_balance
# Return billed - discounts - paid, all Decimal.
def month_balance(billed: Decimal, discounts: Decimal, paid: Decimal) -> Decimal:
    # TODO: subtract discounts and payments from the bill.
    return Decimal("0")


# Exercise 3 - check_allocation
# Raise ValueError("amount must be positive") for amount <= 0 and
# ValueError("amount exceeds balance") for amount > balance.
# Return None otherwise.
def check_allocation(amount: Decimal, balance: Decimal) -> None:
    # TODO: add the two checks and raise the right error.
    return None


# Exercise 4 - Payment dataclass
# Fields: amount: Decimal, note: str = "". Add method is_blank_note() -> bool.
@dataclass
class Payment:
    amount: Decimal
    note: str = ""

    def is_blank_note(self) -> bool:
        # TODO: return True when the note is empty or only spaces.
        return False


# Exercise 5 - catch the error from exercise 3
# Call check_allocation(Decimal("6000"), Decimal("5000")) inside try/except
# and print the error message instead of crashing.
if __name__ == "__main__":
    print("Exercise 1: TODO - format_money")
    print("Exercise 2: TODO - month_balance")
    print("Exercise 3: TODO - check_allocation")
    print("Exercise 4: TODO - Payment.is_blank_note")
    print("Exercise 5: TODO - catch the allocation error")
