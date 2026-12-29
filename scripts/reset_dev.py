"""Clear dev pairing and login state for Phase 8 tests.

Run from the repository root:  python scripts/reset_dev.py

Deletes rows from user_sessions, pairing_codes and devices (tables that exist).
Keeps users, settings, master data and the TLS certificate.
Restart the backend after a reset: login and pairing throttles live in memory.
"""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))

from sqlalchemy import inspect, text  # noqa: E402

from app.config import settings  # noqa: E402
from app.db.session import engine  # noqa: E402

# Child rows first, so foreign keys never block a delete.
TABLES_IN_DELETE_ORDER = ("pairing_codes", "user_sessions", "devices")


def main() -> int:
    if not settings.db_name.endswith(("_dev", "_test")):
        print(
            f"Refusing to reset database '{settings.db_name}': name must end with _dev or _test"
        )
        return 1

    existing = set(inspect(engine).get_table_names())
    to_clear = [name for name in TABLES_IN_DELETE_ORDER if name in existing]
    with engine.begin() as connection:
        counts = {
            name: connection.execute(text(f"DELETE FROM {name}")).rowcount
            for name in to_clear
        }

    print(f"Reset pairing and login state in {settings.db_name}")
    for name in to_clear:
        print(f"  {name}: deleted {counts[name]} rows")
    print("Kept: users, settings, master data, and the TLS certificate.")
    print("Restart the backend to clear the in-memory login and pairing throttles.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
