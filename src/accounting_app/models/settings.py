"""Repository for settings key-value table."""

import sqlite3


def get(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    """Get a setting value by key."""
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_(conn: sqlite3.Connection, key: str, value: str) -> None:
    """Set a setting value (insert or update)."""
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()


def get_all(conn: sqlite3.Connection) -> dict[str, str]:
    """Return all settings as a dictionary."""
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {row["key"]: row["value"] for row in rows}
