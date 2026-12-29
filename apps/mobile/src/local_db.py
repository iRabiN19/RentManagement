"""Local SQLite database on the phone (and for tests on the PC).

Holds only meta and pending_operations for now. The snap_* snapshot tables are
added in Phase 14 from the real sync contract, so they cannot drift from the
backend before offline sync exists.

Money is stored as exact decimal TEXT, never REAL.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = "1"

TABLES: tuple[str, ...] = (
    "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    (
        "CREATE TABLE IF NOT EXISTS pending_operations ("
        "client_uuid TEXT PRIMARY KEY, op_type TEXT NOT NULL, agreement_id INTEGER NOT NULL, "
        "payload_json TEXT NOT NULL, recorded_by_user_id INTEGER, created_at TEXT NOT NULL, "
        "state TEXT NOT NULL DEFAULT 'pending', reason_code TEXT)"
    ),
)


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    with conn:
        for statement in TABLES:
            conn.execute(statement)
        conn.execute(
            "INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)",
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
