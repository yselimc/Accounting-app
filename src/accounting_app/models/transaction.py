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


def get_monthly_summary(conn: sqlite3.Connection, year: int,
                        month: int) -> dict[str, float]:
    """Return total income, total expenses, and net for a given month."""
    row = conn.execute(
        "SELECT "
        "COALESCE(SUM(CASE WHEN transaction_type='income' THEN amount ELSE 0 END), 0) AS total_income, "
        "COALESCE(SUM(CASE WHEN transaction_type='expense' THEN amount ELSE 0 END), 0) AS total_expenses "
        "FROM transactions "
        "WHERE strftime('%Y', date) = ? AND strftime('%m', date) = ?",
        (str(year), f"{month:02d}"),
    ).fetchone()
    income = row["total_income"]
    expenses = row["total_expenses"]
    return {"total_income": income, "total_expenses": expenses, "net": income - expenses}


def get_monthly_by_category(conn: sqlite3.Connection, year: int,
                            month: int) -> list[sqlite3.Row]:
    """Return expense/income totals grouped by category for a month."""
    return conn.execute(
        "SELECT c.name AS category_name, t.transaction_type, SUM(t.amount) AS total "
        "FROM transactions t "
        "LEFT JOIN categories c ON t.category_id = c.id "
        "WHERE strftime('%Y', t.date) = ? AND strftime('%m', t.date) = ? "
        "GROUP BY t.category_id, t.transaction_type "
        "ORDER BY total DESC",
        (str(year), f"{month:02d}"),
    ).fetchall()


def get_yearly_summary(conn: sqlite3.Connection,
                       year: int) -> list[dict[str, float]]:
    """Return monthly income/expense totals for all 12 months of a year."""
    rows = conn.execute(
        "SELECT strftime('%m', date) AS month, "
        "COALESCE(SUM(CASE WHEN transaction_type='income' THEN amount ELSE 0 END), 0) AS income, "
        "COALESCE(SUM(CASE WHEN transaction_type='expense' THEN amount ELSE 0 END), 0) AS expenses "
        "FROM transactions "
        "WHERE strftime('%Y', date) = ? "
        "GROUP BY strftime('%m', date) "
        "ORDER BY month",
        (str(year),),
    ).fetchall()

    # Build a full 12-month list
    monthly = {int(r["month"]): {"income": r["income"], "expenses": r["expenses"]}
               for r in rows}
    return [
        {"month": m,
         "income": monthly.get(m, {}).get("income", 0.0),
         "expenses": monthly.get(m, {}).get("expenses", 0.0)}
        for m in range(1, 13)
    ]
