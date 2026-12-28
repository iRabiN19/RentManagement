"""Diagnostic checks for the mobile app. Each returns {name, ok, detail}."""

from __future__ import annotations

import platform
import sys
import uuid
from datetime import datetime, timezone

from src import local_db
from src.storage import db_path, delete_token, read_token, write_token


def run_app_info(app_version: str, data_dir: str) -> dict:
    return {
        "name": "App info",
        "ok": True,
        "detail": (
            f"platform={platform.system().lower()} python={sys.version.split()[0]} "
            f"app={app_version} data={data_dir}"
        ),
    }


def run_sqlite_check(data_dir: str) -> dict:
    try:
        path = db_path(data_dir)
        conn = local_db.connect(path)
        local_db.ensure_schema(conn)
        marker = f"diag_{uuid.uuid4().hex[:8]}"
        local_db.set_meta(conn, marker, datetime.now(timezone.utc).isoformat())
        value = local_db.get_meta(conn, marker)
        count = conn.execute(
            "SELECT COUNT(*) FROM meta WHERE key LIKE 'diag_%'"
        ).fetchone()[0]
        conn.close()
        ok = value is not None
        return {"name": "SQLite", "ok": ok, "detail": f"{path} · diag rows: {count}"}
    except Exception as exc:
        return {"name": "SQLite", "ok": False, "detail": f"{type(exc).__name__}: {exc}"}


def run_secure_storage_check(data_dir: str) -> dict:
    # Fallback: Flet 1.2.2 has no built-in secure storage, so the device token
    # is kept in an app-private file. RISK: not protected by the OS keystore.
    try:
        marker = "diag_secret"
        write_token(data_dir, marker)
        value = read_token(data_dir)
        delete_token(data_dir)
        ok = value == marker and read_token(data_dir) is None
        return {
            "name": "Token storage (fallback)",
            "ok": ok,
            "detail": (
                f"app-private file OK · RISK: not protected by OS keystore "
                f"(fallback for missing SecureStorage)"
            ),
        }
    except Exception as exc:
        return {
            "name": "Token storage (fallback)",
            "ok": False,
            "detail": f"{type(exc).__name__}: {exc}",
        }


def run_rentcore_check() -> dict:
    try:
        from rentcore.money import format_money
        from decimal import Decimal

        ne = format_money(Decimal("10550"), "ne")
        en = format_money(Decimal("10550"), "en")
        ok = ne == "रु. 10,550"
        return {"name": "Shared code (rentcore)", "ok": ok, "detail": f"ne={ne} en={en}"}
    except Exception as exc:
        return {
            "name": "Shared code (rentcore)",
            "ok": False,
            "detail": f"{type(exc).__name__}: {exc}",
        }


def run_scanner_probe() -> dict:
    return {
        "name": "QR scanner",
        "ok": False,
        "detail": "Scanner not available in this build - manual code entry will be used (D-14).",
    }