"""Repository for bank_accounts table."""

import sqlite3


def create(conn: sqlite3.Connection, name: str, bank_name: str,
           account_number: str = "", account_type: str = "checking",
           currency: str = "TRY") -> int:
    """Insert a bank account and return its id."""
    cursor = conn.execute(
        "INSERT INTO bank_accounts (name, bank_name, account_number, account_type, currency) "
        "VALUES (?, ?, ?, ?, ?)",
        (name, bank_name, account_number, account_type, currency),
    )
    conn.commit()
    return cursor.lastrowid


def get_by_id(conn: sqlite3.Connection, account_id: int) -> sqlite3.Row | None:
    """Return a single bank account by id."""
    return conn.execute(
        "SELECT * FROM bank_accounts WHERE id = ?", (account_id,)
    ).fetchone()


def get_all(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return all bank accounts ordered by name."""
    return conn.execute(
        "SELECT * FROM bank_accounts ORDER BY name"
    ).fetchall()


def update(conn: sqlite3.Connection, account_id: int, **fields) -> None:
    """Update bank account fields by id."""
    allowed = {"name", "bank_name", "account_number", "account_type", "currency"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [account_id]
    conn.execute(f"UPDATE bank_accounts SET {set_clause} WHERE id = ?", values)
    conn.commit()


def delete(conn: sqlite3.Connection, account_id: int) -> None:
    """Delete a bank account by id."""
    conn.execute("DELETE FROM bank_accounts WHERE id = ?", (account_id,))
    conn.commit()


def get_balance(conn: sqlite3.Connection, account_id: int) -> float:
    """Calculate account balance from transactions."""
    row = conn.execute(
        "SELECT COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount "
        "ELSE -amount END), 0) AS balance "
        "FROM transactions WHERE account_id = ?",
        (account_id,),
    ).fetchone()
    return row["balance"]
