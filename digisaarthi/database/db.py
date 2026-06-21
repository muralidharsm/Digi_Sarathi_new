"""SQLite data access. Pure stdlib - no external dependencies."""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from typing import Any

from .. import config


@contextmanager
def connect():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they do not exist."""
    schema = config.SCHEMA_PATH.read_text(encoding="utf-8")
    with connect() as conn:
        conn.executescript(schema)


def get_user(user_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return dict(row) if row else None


def list_users() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY name").fetchall()
    return [dict(r) for r in rows]


def get_usage(user_id: str) -> dict[str, dict[str, Any]]:
    """Return {service: {usage_count, last_used}} for a user."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT service, usage_count, last_used FROM usage_history WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    return {r["service"]: dict(r) for r in rows}


def set_usage(user_id: str, service: str, usage_count: int) -> None:
    with connect() as conn:
        conn.execute(
            """INSERT INTO usage_history (user_id, service, usage_count, last_used)
               VALUES (?, ?, ?, datetime('now'))
               ON CONFLICT(user_id, service)
               DO UPDATE SET usage_count = excluded.usage_count,
                             last_used = datetime('now')""",
            (user_id, service, usage_count),
        )


def increment_usage(user_id: str, service: str) -> None:
    current = get_usage(user_id).get(service, {}).get("usage_count", 0)
    set_usage(user_id, service, current + 1)


def log_event(user_id: str, event_type: str, service: str = "", detail: str = "") -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO adoption_events (user_id, service, event_type, detail) VALUES (?, ?, ?, ?)",
            (user_id, service, event_type, detail),
        )


def log_chat(user_id: str, role: str, message: str, agent: str = "") -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO chat_logs (user_id, role, agent, message) VALUES (?, ?, ?, ?)",
            (user_id, role, agent, message),
        )


def event_counts() -> dict[str, int]:
    """Aggregate counts per event_type - feeds the analytics dashboard."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT event_type, COUNT(*) AS n FROM adoption_events GROUP BY event_type"
        ).fetchall()
    return {r["event_type"]: r["n"] for r in rows}


def events_by_service() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            """SELECT service, event_type, COUNT(*) AS n
               FROM adoption_events
               WHERE service != ''
               GROUP BY service, event_type"""
        ).fetchall()
    return [dict(r) for r in rows]
