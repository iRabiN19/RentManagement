"""Tests for the mobile local SQLite database."""

import sqlite3
import tempfile
from pathlib import Path

from src.local_db import SCHEMA_VERSION, connect, ensure_schema, get_meta, set_meta


def test_ensure_schema_creates_tables(tmp_path):
    db = tmp_path / "t.db"
    conn = connect(db)
    ensure_schema(conn)
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()}
    assert "meta" in tables
    assert "snap_dues" in tables
    assert "pending_operations" in tables
    assert get_meta(conn, "schema_version") == SCHEMA_VERSION
    conn.close()


def test_money_string_round_trip(tmp_path):
    db = tmp_path / "t.db"
    conn = connect(db)
    ensure_schema(conn)
    conn.execute(
        "INSERT INTO snap_dues (id, agreement_id, bs_year, bs_month, due_date_ad, "
        "rent_amount, balance, status) VALUES (?,?,?,?,?,?,?,?)",
        (1, 1, 2081, 8, "2024-12-01", "10550.00", "10550.00", "unpaid"),
    )
    conn.commit()
    row = conn.execute("SELECT rent_amount, balance FROM snap_dues WHERE id=1").fetchone()
    assert row == ("10550.00", "10550.00")
    conn.close()


def test_duplicate_client_uuid_rejected(tmp_path):
    db = tmp_path / "t.db"
    conn = connect(db)
    ensure_schema(conn)
    conn.execute(
        "INSERT INTO pending_operations (client_uuid, op_type, agreement_id, payload_json, "
        "created_at) VALUES (?,?,?,?,?)",
        ("u1", "payment", 1, "{}", "2024-01-01"),
    )
    conn.commit()
    try:
        conn.execute(
            "INSERT INTO pending_operations (client_uuid, op_type, agreement_id, payload_json, "
            "created_at) VALUES (?,?,?,?,?)",
            ("u1", "payment", 1, "{}", "2024-01-01"),
        )
        conn.commit()
        raised = False
    except sqlite3.IntegrityError:
        raised = True
    assert raised
    conn.close()


def test_wal_pragma_set(tmp_path):
    db = tmp_path / "t.db"
    conn = connect(db)
    mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    assert mode.lower() == "wal"
    conn.close()


def test_set_meta_upsert(tmp_path):
    db = tmp_path / "t.db"
    conn = connect(db)
    ensure_schema(conn)
    set_meta(conn, "k", "v1")
    set_meta(conn, "k", "v2")
    assert get_meta(conn, "k") == "v2"
    conn.close()