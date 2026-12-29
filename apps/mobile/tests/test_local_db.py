"""Tests for the mobile local SQLite database."""

import sqlite3

from src.local_db import SCHEMA_VERSION, connect, ensure_schema, get_meta, set_meta


def test_ensure_schema_creates_tables(tmp_path):
    db = tmp_path / "t.db"
    conn = connect(db)
    ensure_schema(conn)
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()}
    assert tables == {"meta", "pending_operations"}
    assert get_meta(conn, "schema_version") == SCHEMA_VERSION
    conn.close()


def test_pending_payload_keeps_decimal_string(tmp_path):
    db = tmp_path / "t.db"
    conn = connect(db)
    ensure_schema(conn)
    conn.execute(
        "INSERT INTO pending_operations (client_uuid, op_type, agreement_id, "
        "payload_json, created_at) VALUES (?,?,?,?,?)",
        ("u1", "payment", 1, '{"amount": "10550.00"}', "2024-01-01"),
    )
    conn.commit()
    payload = conn.execute(
        "SELECT payload_json FROM pending_operations WHERE client_uuid = 'u1'"
    ).fetchone()[0]
    assert payload == '{"amount": "10550.00"}'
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
