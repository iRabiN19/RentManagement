"""Save a copy of a dev/test MySQL database with mysqldump.

Run from the repository root:  python scripts/backup_dev.py
"""

import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ENV_FILE = REPO / "backend" / ".env"


def read_env() -> dict[str, str]:
    """Read KEY=VALUE lines from backend/.env; environment variables win."""
    values: dict[str, str] = {}
    if ENV_FILE.is_file():
        for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    for key in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME", "MYSQL_BIN_DIR"):
        if key in os.environ:
            values[key] = os.environ[key]
    return values


def find_client(name: str, bin_dir: str) -> str | None:
    if bin_dir:
        candidate = Path(bin_dir) / f"{name}.exe"
        if candidate.is_file():
            return str(candidate)
        candidate = Path(bin_dir) / name
        if candidate.is_file():
            return str(candidate)
    return shutil.which(name)


def write_defaults(env: dict[str, str]) -> Path:
    lines = [
        "[client]",
        f"host={env.get('DB_HOST', '127.0.0.1')}",
        f"port={env.get('DB_PORT', '3306')}",
        f"user={env.get('DB_USER', 'rentapp')}",
        f"password={env.get('DB_PASSWORD', '')}",
        "",
    ]
    handle, path = tempfile.mkstemp(prefix="rentapp_my_", suffix=".cnf")
    os.close(handle)
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    return Path(path)


def main() -> int:
    env = read_env()
    db_name = env.get("DB_NAME", "")
    if not (db_name.endswith("_dev") or db_name.endswith("_test")):
        print(f"Refusing to back up database '{db_name}': name must end with _dev or _test")
        return 1

    tool = find_client("mysqldump", env.get("MYSQL_BIN_DIR", ""))
    if tool is None:
        print("mysqldump not found. Set MYSQL_BIN_DIR in backend/.env or add MySQL bin to PATH.")
        return 1

    backup_dir = REPO / "backups" / "dev"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = backup_dir / f"{db_name}_{stamp}.sql"

    defaults = write_defaults(env)
    try:
        result = subprocess.run(
            [
                tool,
                f"--defaults-extra-file={defaults}",
                "--single-transaction",
                "--routines",
                "--events",
                f"--result-file={out_file}",
                db_name,
            ],
            capture_output=True,
            text=True,
        )
    finally:
        defaults.unlink(missing_ok=True)

    if result.returncode != 0:
        print(f"Backup failed: {result.stderr.strip()}")
        return 1
    size = out_file.stat().st_size
    print(f"Backup written: {out_file} ({size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
