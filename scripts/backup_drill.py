"""Backup and restore drill on a test database.

Run from the repository root:  python scripts/backup_drill.py

Steps:
1. Use the test database (DB_NAME + "_test", or DB_NAME itself if it ends _test).
   Never touches rentdb or the dev database.
2. Run migrations, then insert a unique marker row.
3. Run scripts/backup_dev.py against the test database.
4. Delete the marker row (simulate data loss).
5. Run scripts/restore_dev.py with the backup file.
6. Check that the marker row is back.
7. Remove the marker row and the drill backup file.

Prints "BACKUP DRILL OK" on success.
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BACKEND = REPO / "backend"
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

from backup_dev import read_env  # noqa: E402

MARKER_PREFIX = "Drill Marker"


def _run(args: list[str], *, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stdout.strip())
        print(result.stderr.strip())
        raise SystemExit(f"Command failed: {' '.join(args)}")
    return result


def main() -> int:
    env = read_env()
    base = env.get("DB_NAME", "")
    sub_env = {**os.environ, "DB_NAME": base}
    if base.endswith("_test"):
        drill_db = base
    elif base.endswith("_dev"):
        drill_db = f"{base}_test"
    else:
        print(f"Refusing to run: DB_NAME must end with _dev or _test (got '{base}')")
        return 1
    if not drill_db.endswith("_test") or drill_db == "rentdb_test":
        print(f"Refusing to run on '{drill_db}': use a disposable _test database")
        return 1

    sub_env["DB_NAME"] = drill_db
    sys.path.insert(0, str(BACKEND))
    os.environ["DB_NAME"] = drill_db
    from sqlalchemy import delete, select  # noqa: E402
    from sqlalchemy.orm import Session  # noqa: E402

    from app.config import settings  # noqa: E402
    from app.db.models import Property  # noqa: E402
    from app.db.session import make_engine  # noqa: E402

    engine = make_engine(settings.database_url)
    marker = f"{MARKER_PREFIX} {datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
    backup_file: Path | None = None

    print(f"Backup drill database: {drill_db}")
    try:
        print("1. Migrate drill database")
        _run(
            [sys.executable, "-m", "alembic", "-c", "alembic.ini", "upgrade", "head"],
            cwd=BACKEND,
            env={**os.environ, "DATABASE_URL_OVERRIDE": settings.database_url},
        )

        print(f"2. Insert marker row: {marker}")
        with Session(engine) as session:
            session.add(Property(name=marker))
            session.commit()

        print("3. Run backup_dev.py")
        backup_run = _run(
            [sys.executable, str(SCRIPTS / "backup_dev.py")], cwd=REPO, env=sub_env
        )
        print("   " + backup_run.stdout.strip())
        for line in backup_run.stdout.splitlines():
            if line.startswith("Backup written: "):
                backup_file = Path(line.split(": ", 1)[1].rsplit(" (", 1)[0])
        if backup_file is None or not backup_file.is_file() or backup_file.stat().st_size == 0:
            raise SystemExit("Backup file was not created")

        print("4. Delete marker row (simulate data loss)")
        with Session(engine) as session:
            session.execute(delete(Property).where(Property.name == marker))
            session.commit()
            gone = session.scalar(select(Property).where(Property.name == marker))
        if gone is not None:
            raise SystemExit("Marker row was not deleted before restore")

        print("5. Run restore_dev.py")
        restore_run = _run(
            [sys.executable, str(SCRIPTS / "restore_dev.py"), str(backup_file)],
            cwd=REPO,
            env=sub_env,
        )
        print("   " + restore_run.stdout.strip())

        print("6. Check marker row after restore")
        with Session(engine) as session:
            restored = session.scalar(select(Property).where(Property.name == marker))
        if restored is None:
            raise SystemExit("Marker row is missing after restore")
        print("   Marker row found")

    finally:
        with Session(engine) as session:
            session.execute(delete(Property).where(Property.name == marker))
            session.commit()
        if backup_file is not None and backup_file.is_file():
            backup_file.unlink()
        engine.dispose()

    print()
    print("BACKUP DRILL OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
