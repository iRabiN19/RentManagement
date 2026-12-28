"""Bill version 2: Phase 1's bill built from a class, functions and one error case.

Run from the repository root:  python lessons/phase2/bill_v2.py
"""

from dataclasses import dataclass
from decimal import Decimal

RATE_PER_UNIT = Decimal("15")


class ReadingTooLowError(ValueError):
    """Raised when the new meter reading is lower than the previous one."""


@dataclass
class TenantBill:
    name: str
    unit: str
    rent: Decimal
    water: Decimal
    waste: Decimal
    last_reading: int
    new_reading: int | None = None

    def electricity(self) -> Decimal:
        if self.new_reading is None:
            return Decimal("0")
        units = self.new_reading - self.last_reading
        if units < 0:
            raise ReadingTooLowError(
                f"{self.name}: new reading {self.new_reading} is lower than {self.last_reading}"
            )
        return Decimal(units) * RATE_PER_UNIT

    def total(self) -> Decimal:
        return self.rent + self.electricity() + self.water + self.waste

    def reading_note(self) -> str:
        if self.new_reading is None:
            return "reading pending"
        return f"{self.new_reading - self.last_reading} units x {RATE_PER_UNIT}"


def format_money(amount: Decimal) -> str:
    """Format an amount with thousands commas: 10550 -> 'Rs 10,550'."""
    if amount == amount.to_integral_value():
        return f"Rs {int(amount):,}"
    return f"Rs {amount:,.2f}"


def print_bill(bill: TenantBill) -> None:
    try:
        electricity = bill.electricity()
    except ReadingTooLowError as error:
        print(f"ERROR: {error}")
        return
    print(f"{bill.name} - {bill.unit}")
    print(f"  rent        {format_money(bill.rent):>12}")
    print(f"  electricity {format_money(electricity):>12}  ({bill.reading_note()})")
    print(f"  water       {format_money(bill.water):>12}")
    print(f"  waste       {format_money(bill.waste):>12}")
    print(f"  total       {format_money(bill.total()):>12}")
    print()


def main() -> None:
    bills = [
        TenantBill("Sita", "Flat 2B", Decimal("9000"), Decimal("500"), Decimal("300"), 1200, 1250),
        TenantBill("Hari", "Shop 1", Decimal("12000"), Decimal("0"), Decimal("300"), 400),
    ]
    for bill in bills:
        print_bill(bill)


if __name__ == "__main__":
    main()
