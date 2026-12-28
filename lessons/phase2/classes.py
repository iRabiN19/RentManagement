"""Classes lesson: a TenantBill dataclass with a total() method.

Run from the repository root:  python lessons/phase2/classes.py
"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class TenantBill:
    name: str
    unit: str
    rent: Decimal
    water: Decimal = Decimal("0")
    waste: Decimal = Decimal("0")

    def total(self) -> Decimal:
        return self.rent + self.water + self.waste


sita = TenantBill("Sita", "Flat 2B", Decimal("9000"), Decimal("500"), Decimal("300"))
print(sita.name)
print(sita.total())
print(sita)
