"""Business logic for transaction operations."""

import sqlite3
from datetime import datetime

from accounting_app.models import transaction


_VALID_TYPES = {"income", "expense"}


def validate_transaction(date_str: str, amount: float,
                         transaction_type: str) -> list[str]:
    """Return validation error messages (empty if valid)."""
    errors = []
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        errors.append("Date must be in YYYY-MM-DD format.")
    if amount <= 0:
        errors.append("Amount must be greater than zero.")
    if transaction_type not in _VALID_TYPES:
        errors.append("Transaction type must be 'income' or 'expense'.")
    return errors


def create_transaction(conn: sqlite3.Connection, account_id: int, date: str,
                       amount: float, transaction_type: str,
                       description: str = "", category_id: int | None = None,
                       reference: str = "") -> int:
    """Validate and create a transaction. Returns the new transaction id."""
    errors = validate_transaction(date, amount, transaction_type)
    if errors:
        raise ValueError("\n".join(errors))
    return transaction.create(conn, account_id, date, amount, transaction_type,
                              description, category_id, reference)


def get_transactions(conn: sqlite3.Connection, **filters) -> list[sqlite3.Row]:
    """Return filtered transactions."""
    return transaction.get_all(conn, **filters)


def update_transaction(conn: sqlite3.Connection, txn_id: int, **fields) -> None:
    """Validate and update transaction fields."""
    if "amount" in fields and fields["amount"] <= 0:
        raise ValueError("Amount must be greater than zero.")
    if "transaction_type" in fields and fields["transaction_type"] not in _VALID_TYPES:
        raise ValueError("Transaction type must be 'income' or 'expense'.")
    transaction.update(conn, txn_id, **fields)


def delete_transaction(conn: sqlite3.Connection, txn_id: int) -> None:
    """Delete a transaction."""
    transaction.delete(conn, txn_id)
