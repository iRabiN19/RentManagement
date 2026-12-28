"""Money lesson: why Decimal is used for rupees instead of float.

Run from the repository root:  python lessons/phase1/money_basics.py
"""

from decimal import Decimal

# Part 1: float error vs exact Decimal
print("float:  ", 0.1 + 0.2)
print("Decimal:", Decimal("0.1") + Decimal("0.2"))

rent = Decimal("9000")
electricity = Decimal("50") * Decimal("15")
total = rent + electricity
paid = Decimal("9500")
balance = total - paid

print(f"Total: Rs {total:,}")
print(f"Balance: Rs {balance:,}")

# Part 2: f-string formatting cases
name = "Sita"
unit = "Flat 2B"
amount = 12500
print(f"{name} - {unit}: Rs {amount:,}")
print(f"[{name:>10}]")
print("Mangsir " + str(2082))
print(len(name), name[0], name.split())
