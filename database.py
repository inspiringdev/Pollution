"""
database.py — Local SQLite storage for Eco Monitor (personal use only).

Everything lives in a single local file: eco_monitor.db
Nothing here ever talks to the network. Notifications (SMS/email) are
handled separately in notify.py and only ever go to the one address/number
you configure for yourself in setup.
"""

import sqlite3
import json
from datetime import datetime, date
from pathlib import Path

DB_PATH = Path(__file__).parent / "eco_monitor.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS user (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            face_model_path TEXT,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS violations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            violation_type TEXT NOT NULL,
            demerit_points INTEGER NOT NULL,
            timestamp TEXT NOT NULL,
            evidence_path TEXT,
            confirmed_by_user INTEGER NOT NULL DEFAULT 1,
            triggered_fine INTEGER NOT NULL DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS penalties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            violation_id INTEGER REFERENCES violations(id),
            fine_amount REAL NOT NULL,
            issued_date TEXT NOT NULL,
            due_date TEXT,
            paid INTEGER NOT NULL DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS monthly_counters (
            month_key TEXT PRIMARY KEY,   -- e.g. "2026-07"
            current_points INTEGER NOT NULL DEFAULT 0,
            total_violations INTEGER NOT NULL DEFAULT 0,
            total_fines REAL NOT NULL DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


def month_key(dt=None):
    dt = dt or date.today()
    return f"{dt.year:04d}-{dt.month:02d}"


def get_or_create_month_row(conn, mkey):
    cur = conn.cursor()
    cur.execute("SELECT * FROM monthly_counters WHERE month_key = ?", (mkey,))
    row = cur.fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO monthly_counters (month_key, current_points, total_violations, total_fines) "
            "VALUES (?, 0, 0, 0)",
            (mkey,),
        )
        conn.commit()
        cur.execute("SELECT * FROM monthly_counters WHERE month_key = ?", (mkey,))
        row = cur.fetchone()
    return row


def save_user(name, phone, email, face_model_path):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM user WHERE id = 1")
    cur.execute(
        "INSERT INTO user (id, name, phone, email, face_model_path, created_at) "
        "VALUES (1, ?, ?, ?, ?, ?)",
        (name, phone, email, face_model_path, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_user():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM user WHERE id = 1")
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def log_violation(violation_type, demerit_points, evidence_path=None, penalty_threshold=10, fine_amount=100):
    """
    Records a confirmed violation, updates the running monthly point total,
    and returns whether this violation pushed points over the fine threshold.
    """
    conn = get_connection()
    cur = conn.cursor()
    now = datetime.now()
    mkey = month_key(now.date())

    get_or_create_month_row(conn, mkey)

    cur.execute(
        "INSERT INTO violations (violation_type, demerit_points, timestamp, evidence_path, confirmed_by_user) "
        "VALUES (?, ?, ?, ?, 1)",
        (violation_type, demerit_points, now.isoformat(), evidence_path),
    )
    violation_id = cur.lastrowid

    cur.execute(
        "UPDATE monthly_counters SET current_points = current_points + ?, "
        "total_violations = total_violations + 1 WHERE month_key = ?",
        (demerit_points, mkey),
    )
    conn.commit()

    cur.execute("SELECT current_points FROM monthly_counters WHERE month_key = ?", (mkey,))
    current_points = cur.fetchone()["current_points"]

    fine_issued = False
    if current_points >= penalty_threshold:
        fine_issued = True
        cur.execute(
            "UPDATE violations SET triggered_fine = 1 WHERE id = ?", (violation_id,)
        )
        due = now.date().isoformat()
        cur.execute(
            "INSERT INTO penalties (violation_id, fine_amount, issued_date, due_date, paid) "
            "VALUES (?, ?, ?, ?, 0)",
            (violation_id, fine_amount, now.isoformat(), due),
        )
        cur.execute(
            "UPDATE monthly_counters SET current_points = 0, total_fines = total_fines + ? "
            "WHERE month_key = ?",
            (fine_amount, mkey),
        )
        conn.commit()

    conn.close()
    return {
        "violation_id": violation_id,
        "current_points": 0 if fine_issued else current_points,
        "fine_issued": fine_issued,
        "fine_amount": fine_amount if fine_issued else 0,
    }


def get_status(mkey=None):
    conn = get_connection()
    mkey = mkey or month_key()
    row = get_or_create_month_row(conn, mkey)
    conn.close()
    return dict(row)


def get_recent_violations(limit=20):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM violations ORDER BY timestamp DESC LIMIT ?", (limit,)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_month_violations(mkey=None):
    mkey = mkey or month_key()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM violations WHERE timestamp LIKE ? ORDER BY timestamp",
        (f"{mkey}%",),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def violation_breakdown(mkey=None):
    rows = get_month_violations(mkey)
    breakdown = {}
    for r in rows:
        breakdown[r["violation_type"]] = breakdown.get(r["violation_type"], 0) + 1
    return breakdown
