"""Bill calculator lesson: one month's bill for two tenants, printed as text.

Run from the repository root:  python lessons/phase1/bill_calculator.py
"""

from decimal import Decimal

RATE_PER_UNIT = Decimal("15")
tenants = [
    {
        "name": "Sita",
        "unit": "Flat 2B",
        "rent": Decimal("9000"),
        "water": Decimal("500"),
        "waste": Decimal("300"),
        "last_reading": 1200,
        "new_reading": 1250,
    },
    {
        "name": "Hari",
        "unit": "Shop 1",
        "rent": Decimal("12000"),
        "water": Decimal("0"),
        "waste": Decimal("300"),
        "last_reading": 400,
        "new_reading": None,
    },
]

for tenant in tenants:
    rent = tenant["rent"]
    water = tenant["water"]
    waste = tenant["waste"]
    new_reading = tenant["new_reading"]

    if new_reading is None:
        electricity = Decimal("0")
        reading_note = "reading pending"
    else:
        units = new_reading - tenant["last_reading"]
        if units < 0:
            print(f"{tenant['name']}: ERROR new reading is lower than the last reading")
            continue
        electricity = Decimal(units) * RATE_PER_UNIT
        reading_note = f"{units} units x {RATE_PER_UNIT}"

    total = rent + electricity + water + waste

    print(f"{tenant['name']} - {tenant['unit']}")
    print(f"  rent        {rent:>10}")
    print(f"  electricity {electricity:>10}  ({reading_note})")
    print(f"  water       {water:>10}")
    print(f"  waste       {waste:>10}")
    print(f"  total       {total:>10}")
    print()
