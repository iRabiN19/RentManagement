"""Worked answers to the five Phase 1 practice exercises.

Run from the repository root:  python lessons/phase1/answers.py
"""

from decimal import Decimal

# Exercise 1 - three tenants in a list of dictionaries
tenants = [
    {"name": "Sita", "unit": "Flat 2B", "rent": Decimal("9000")},
    {"name": "Hari", "unit": "Shop 1", "rent": Decimal("12000")},
    {"name": "Gita", "unit": "Flat 1A", "rent": Decimal("8000")},
]
for tenant in tenants:
    print(f"{tenant['name']} ({tenant['unit']}): Rs {tenant['rent']:,}")
print()

# Exercise 2 - status words from a boolean and balances
bill = Decimal("10550")
cases = [
    (True, Decimal("0")),
    (False, bill),
    (False, Decimal("10000")),
    (False, Decimal("0")),
]
for reading_pending, paid in cases:
    balance = bill - paid
    if reading_pending:
        status = "reading pending"
    elif balance == 0:
        status = "paid"
    elif balance < bill:
        status = "partly paid"
    else:
        status = "unpaid"
    print(status)
print()

# Exercise 3 - electricity with Decimal
units = 1250 - 1200
electricity = Decimal(units) * Decimal("15")
print(f"Electricity: Rs {electricity:,}")

# Exercise 4 - months with a numbered loop
months = ["Kartik", "Mangsir", "Poush"]
for index, month in enumerate(months, start=1):
    print(f"{index}. {month}")
print()

# Exercise 5 - right-aligned bill table for one tenant
bill_lines = [
    ("rent", Decimal("9000")),
    ("electricity", Decimal("750")),
    ("water", Decimal("500")),
    ("waste", Decimal("300")),
    ("total", Decimal("10550")),
]
for label, amount in bill_lines:
    print(f"{label:<12}{amount:>10}")
