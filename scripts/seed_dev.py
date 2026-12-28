"""Fill rentdb_dev with fake demo data (idempotent).

Run from the repository root:  python scripts/seed_dev.py
"""

import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import settings  # noqa: E402
from app.db.models import Agreement, Property, Tenant, Unit  # noqa: E402
from app.db.session import engine  # noqa: E402


def main() -> int:
    if not settings.db_name.endswith("_dev"):
        print(f"Refusing to seed database '{settings.db_name}': name must end with _dev")
        return 1

    with Session(engine) as session:
        existing = session.scalar(select(Property).where(Property.name == "Ghar 1"))
        if existing is not None:
            print("Seed data already present")
            return 0

        prop = Property(name="Ghar 1", address="Ward 5, Lalitpur")
        flat = Unit(property=prop, label="Flat 2B", unit_type="flat", floor="Second")
        shop = Unit(property=prop, label="Shop 1", unit_type="shop", floor="Ground")
        sita = Tenant(full_name="Sita Sharma", phone="9800000001")
        hari = Tenant(full_name="Hari Thapa", phone="9800000002")
        start = date(2025, 4, 14)

        session.add_all([prop, flat, shop, sita, hari])
        session.flush()
        session.add_all(
            [
                Agreement(
                    tenant_id=sita.id,
                    unit_id=flat.id,
                    start_date_ad=start,
                    due_day_bs=5,
                    monthly_rent=Decimal("9000.00"),
                    deposit_amount=Decimal("9000.00"),
                    electricity_enabled=True,
                    electricity_start_reading=Decimal("1200.00"),
                    water_enabled=True,
                    water_amount=Decimal("500.00"),
                    waste_enabled=True,
                    waste_amount=Decimal("300.00"),
                ),
                Agreement(
                    tenant_id=hari.id,
                    unit_id=shop.id,
                    start_date_ad=start,
                    due_day_bs=5,
                    monthly_rent=Decimal("12000.00"),
                    deposit_amount=Decimal("0"),
                    electricity_enabled=True,
                    electricity_start_reading=Decimal("400.00"),
                    water_enabled=False,
                    water_amount=Decimal("0"),
                    waste_enabled=True,
                    waste_amount=Decimal("300.00"),
                ),
            ]
        )
        session.commit()
    print("Seed data inserted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
