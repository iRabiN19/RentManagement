"""Restore a dev/test MySQL database from a backup file.

Run from the repository root:  python scripts/restore_dev.py backups\\dev\\<file>.sql
"""

import os
import shutil
import subprocess
import sys
import tempfile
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
    if len(sys.argv) != 2:
        print("Usage: python scripts/restore_dev.py <backup file>")
        return 1
    backup_file = Path(sys.argv[1])
    if not backup_file.is_file():
        print(f"Backup file not found: {backup_file}")
        return 1

    env = read_env()
    db_name = env.get("DB_NAME", "")
    if not (db_name.endswith("_dev") or db_name.endswith("_test")):
        print(f"Refusing to restore database '{db_name}': name must end with _dev or _test")
        return 1

    tool = find_client("mysql", env.get("MYSQL_BIN_DIR", ""))
    if tool is None:
        print("mysql client not found. Set MYSQL_BIN_DIR in backend/.env or add MySQL bin to PATH.")
        return 1

    print(f"Restoring {backup_file.name} into {db_name}")
    defaults = write_defaults(env)
    try:
        with backup_file.open("rb") as handle:
            result = subprocess.run(
                [tool, f"--defaults-extra-file={defaults}", db_name],
                stdin=handle,
                capture_output=True,
            )
    finally:
        defaults.unlink(missing_ok=True)

    if result.returncode != 0:
        print("Restore failed:", result.stderr.decode(errors="replace").strip())
        return 1
    print(f"Restored {backup_file.name} into {db_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
