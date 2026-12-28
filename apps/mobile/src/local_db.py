"""Local SQLite database on the phone (and for tests on the PC).

Money is stored as exact decimal TEXT, never REAL.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = "1"

TABLES: dict[str, str] = {
    "meta": "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "pending_operations": (
        "CREATE TABLE IF NOT EXISTS pending_operations ("
        "client_uuid TEXT PRIMARY KEY, op_type TEXT NOT NULL, agreement_id INTEGER NOT NULL, "
        "payload_json TEXT NOT NULL, recorded_by_user_id INTEGER, created_at TEXT NOT NULL, "
        "state TEXT NOT NULL DEFAULT 'pending', reason_code TEXT)"
    ),
    "snap_meta": "CREATE TABLE IF NOT EXISTS snap_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "snap_properties": (
        "CREATE TABLE IF NOT EXISTS snap_properties ("
        "id INTEGER PRIMARY KEY, name TEXT NOT NULL, address TEXT, is_archived INTEGER NOT NULL DEFAULT 0)"
    ),
    "snap_units": (
        "CREATE TABLE IF NOT EXISTS snap_units ("
        "id INTEGER PRIMARY KEY, property_id INTEGER NOT NULL, label TEXT NOT NULL, "
        "unit_type TEXT NOT NULL, floor TEXT, is_archived INTEGER NOT NULL DEFAULT 0)"
    ),
    "snap_tenants": (
        "CREATE TABLE IF NOT EXISTS snap_tenants ("
        "id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, phone TEXT, is_former INTEGER NOT NULL DEFAULT 0)"
    ),
    "snap_agreements": (
        "CREATE TABLE IF NOT EXISTS snap_agreements ("
        "id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, unit_id INTEGER NOT NULL, "
        "start_date_ad TEXT NOT NULL, due_day_bs INTEGER NOT NULL, monthly_rent TEXT NOT NULL, "
        "status TEXT NOT NULL, electricity_enabled INTEGER NOT NULL DEFAULT 0, "
        "electricity_start_reading TEXT, water_enabled INTEGER NOT NULL DEFAULT 0, "
        "water_amount TEXT NOT NULL DEFAULT '0', waste_enabled INTEGER NOT NULL DEFAULT 0, "
        "waste_amount TEXT NOT NULL DEFAULT '0')"
    ),
    "snap_rent_changes": (
        "CREATE TABLE IF NOT EXISTS snap_rent_changes ("
        "id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, "
        "effective_bs_year INTEGER NOT NULL, effective_bs_month INTEGER NOT NULL, "
        "new_rent TEXT NOT NULL)"
    ),
    "snap_readings": (
        "CREATE TABLE IF NOT EXISTS snap_readings ("
        "id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, bs_year INTEGER NOT NULL, "
        "bs_month INTEGER NOT NULL, previous_reading TEXT NOT NULL, new_reading TEXT NOT NULL, "
        "units_used TEXT NOT NULL, rate_per_unit TEXT NOT NULL, amount TEXT NOT NULL)"
    ),
    "snap_dues": (
        "CREATE TABLE IF NOT EXISTS snap_dues ("
        "id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, bs_year INTEGER NOT NULL, "
        "bs_month INTEGER NOT NULL, due_date_ad TEXT NOT NULL, rent_amount TEXT NOT NULL, "
        "electricity_amount TEXT NOT NULL DEFAULT '0', water_amount TEXT NOT NULL DEFAULT '0', "
        "waste_amount TEXT NOT NULL DEFAULT '0', opening_applied TEXT NOT NULL DEFAULT '0', "
        "discounts_total TEXT NOT NULL DEFAULT '0', paid_total TEXT NOT NULL DEFAULT '0', "
        "balance TEXT NOT NULL, status TEXT NOT NULL, overdue_days INTEGER NOT NULL DEFAULT 0, "
        "reading_pending INTEGER NOT NULL DEFAULT 0)"
    ),
    "snap_payments": (
        "CREATE TABLE IF NOT EXISTS snap_payments ("
        "id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, receipt_number TEXT NOT NULL, "
        "bs_year INTEGER NOT NULL, bs_month INTEGER NOT NULL, amount TEXT NOT NULL, "
        "paid_at TEXT NOT NULL, method TEXT NOT NULL DEFAULT 'cash')"
    ),
}


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    with conn:
        for statement in TABLES.values():
            conn.execute(statement)
        conn.execute(
            "INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)",
            (SCHEMA_VERSION,),
        )
        conn.execute(
            "INSERT OR IGNORE INTO snap_meta (key, value) VALUES ('schema_version', ?)",
            (SCHEMA_VERSION,),
        )


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )