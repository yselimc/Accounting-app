"""Repository for categories table."""

import sqlite3


def create(conn: sqlite3.Connection, name: str, type_: str = "both",
           parent_id: int | None = None) -> int:
    """Insert a category and return its id."""
    cursor = conn.execute(
        "INSERT INTO categories (name, type, parent_id) VALUES (?, ?, ?)",
        (name, type_, parent_id),
    )
    conn.commit()
    return cursor.lastrowid


def get_by_id(conn: sqlite3.Connection, category_id: int) -> sqlite3.Row | None:
    """Return a single category by id."""
    return conn.execute(
        "SELECT * FROM categories WHERE id = ?", (category_id,)
    ).fetchone()


def get_all(conn: sqlite3.Connection, type_filter: str | None = None) -> list[sqlite3.Row]:
    """Return all categories, optionally filtered by type."""
    if type_filter:
        return conn.execute(
            "SELECT * FROM categories WHERE type = ? OR type = 'both' ORDER BY name",
            (type_filter,),
        ).fetchall()
    return conn.execute("SELECT * FROM categories ORDER BY name").fetchall()


def update(conn: sqlite3.Connection, category_id: int, **fields) -> None:
    """Update category fields by id."""
    allowed = {"name", "type", "parent_id"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [category_id]
    conn.execute(f"UPDATE categories SET {set_clause} WHERE id = ?", values)
    conn.commit()


def delete(conn: sqlite3.Connection, category_id: int) -> None:
    """Delete a category by id."""
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
