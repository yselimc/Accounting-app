"""Repository for transactions table."""

import hashlib
import sqlite3


def _compute_hash(date: str, amount: float, description: str) -> str:
    """SHA-256 hash for duplicate detection."""
    raw = f"{date}|{amount}|{description}"
    return hashlib.sha256(raw.encode()).hexdigest()


def create(conn: sqlite3.Connection, account_id: int, date: str,
           amount: float, transaction_type: str, description: str = "",
           category_id: int | None = None, reference: str = "",
           import_hash: str | None = None) -> int:
    """Insert a transaction and return its id."""
    if import_hash is None:
        import_hash = _compute_hash(date, amount, description)
    cursor = conn.execute(
        "INSERT INTO transactions "
        "(account_id, date, description, amount, category_id, transaction_type, reference, import_hash) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (account_id, date, description, amount, category_id, transaction_type, reference, import_hash),
    )
    conn.commit()
    return cursor.lastrowid


def get_by_id(conn: sqlite3.Connection, txn_id: int) -> sqlite3.Row | None:
    """Return a single transaction by id."""
    return conn.execute(
        "SELECT * FROM transactions WHERE id = ?", (txn_id,)
    ).fetchone()


def get_all(conn: sqlite3.Connection, account_id: int | None = None,
            category_id: int | None = None,
            transaction_type: str | None = None,
            date_from: str | None = None,
            date_to: str | None = None,
            search: str | None = None) -> list[sqlite3.Row]:
    """Return transactions with optional filters."""
    query = "SELECT * FROM transactions WHERE 1=1"
    params: list = []

    if account_id is not None:
        query += " AND account_id = ?"
        params.append(account_id)
    if category_id is not None:
        query += " AND category_id = ?"
        params.append(category_id)
    if transaction_type is not None:
        query += " AND transaction_type = ?"
        params.append(transaction_type)
    if date_from is not None:
        query += " AND date >= ?"
        params.append(date_from)
    if date_to is not None:
        query += " AND date <= ?"
        params.append(date_to)
    if search:
        query += " AND description LIKE ?"
        params.append(f"%{search}%")

    query += " ORDER BY date DESC"
    return conn.execute(query, params).fetchall()


def update(conn: sqlite3.Connection, txn_id: int, **fields) -> None:
    """Update transaction fields by id."""
    allowed = {"date", "description", "amount", "category_id",
               "transaction_type", "reference"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [txn_id]
    conn.execute(f"UPDATE transactions SET {set_clause} WHERE id = ?", values)
    conn.commit()


def delete(conn: sqlite3.Connection, txn_id: int) -> None:
    """Delete a transaction by id."""
    conn.execute("DELETE FROM transactions WHERE id = ?", (txn_id,))
    conn.commit()


def hash_exists(conn: sqlite3.Connection, import_hash: str) -> bool:
    """Check if a transaction with this import hash already exists."""
    row = conn.execute(
        "SELECT 1 FROM transactions WHERE import_hash = ?", (import_hash,)
    ).fetchone()
    return row is not None
