"""Diagnostic checks for the mobile app.

Each check returns {key, status, detail} and never raises. ``key`` is the
labels.py entry for the card title. ``status`` is "ok", "failed" or "info" and
maps to a status.<status> entry in labels.py.
"""

from __future__ import annotations

import platform
import sys
import uuid
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal

from src import local_db
from src.storage import db_path, delete_token, read_token, write_token

try:
    from src.build_info import BUILD_COMMIT
except ImportError:
    BUILD_COMMIT = "unknown"


def _result(key: str, status: str, detail: str) -> dict:
    return {"key": key, "status": status, "detail": detail}


def _error(key: str, exc: Exception) -> dict:
    return _result(key, "failed", f"{type(exc).__name__}: {exc}")


def run_app_info(app_version: str, data_dir: str, device: str = "") -> dict:
    parts = [
        f"platform={platform.system().lower()}",
        f"python={sys.version.split()[0]}",
        f"app={app_version}",
        f"commit={BUILD_COMMIT}",
        f"data={data_dir}",
    ]
    if device:
        parts.insert(0, f"device={device}")
    return _result("check.app", "ok", " ".join(parts))


def run_sqlite_check(data_dir: str) -> dict:
    path = db_path(data_dir)
    try:
        with closing(local_db.connect(path)) as conn:
            local_db.ensure_schema(conn)
            marker = f"diag_{uuid.uuid4().hex[:8]}"
            local_db.set_meta(conn, marker, datetime.now(timezone.utc).isoformat())
            value = local_db.get_meta(conn, marker)
            count = conn.execute(
                "SELECT COUNT(*) FROM meta WHERE key LIKE 'diag_%'"
            ).fetchone()[0]
            # Remove older diag rows after counting; keep only this run's marker.
            with conn:
                conn.execute(
                    "DELETE FROM meta WHERE key LIKE 'diag_%' AND key != ?",
                    (marker,),
                )
        status = "ok" if value is not None else "failed"
        return _result("check.sqlite", status, f"{path} · diag rows: {count}")
    except Exception as exc:
        return _error("check.sqlite", exc)


def run_secure_storage_check(data_dir: str) -> dict:
    # Fallback: Flet 1.2.2 has no SecureStorage, so the device token is kept in
    # an app-private file. RISK: not protected by the OS keystore.
    try:
        marker = "diag_secret"
        write_token(data_dir, marker)
        value = read_token(data_dir)
        delete_token(data_dir)
        ok = value == marker and read_token(data_dir) is None
        detail = (
            "app-private file (fallback: SecureStorage missing) · "
            "RISK: not protected by OS keystore"
        )
        return _result("check.secure", "ok" if ok else "failed", detail)
    except Exception as exc:
        return _error("check.secure", exc)


def run_rentcore_check() -> dict:
    try:
        from rentcore.money import format_money

        ne = format_money(Decimal("10550"), "ne")
        en = format_money(Decimal("10550"), "en")
        ok = ne == "रु. 10,550"
        return _result(
            "check.rentcore", "ok" if ok else "failed", f"ne={ne} en={en}"
        )
    except Exception as exc:
        return _error("check.rentcore", exc)


def run_scanner_probe() -> dict:
    return _result(
        "check.scanner",
        "info",
        "Scanner not available in this build - manual code entry will be used (D-14).",
    )
