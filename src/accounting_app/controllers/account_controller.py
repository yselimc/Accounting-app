"""Business logic for bank account operations."""

import sqlite3

from accounting_app.models import bank_account


_VALID_TYPES = {"checking", "savings", "business"}


def validate_account(name: str, bank_name: str, account_type: str) -> list[str]:
    """Return a list of validation error messages (empty if valid)."""
    errors = []
    if not name.strip():
        errors.append("Account name is required.")
    if not bank_name.strip():
        errors.append("Bank name is required.")
    if account_type not in _VALID_TYPES:
        errors.append(f"Account type must be one of: {', '.join(sorted(_VALID_TYPES))}.")
    return errors


def create_account(conn: sqlite3.Connection, name: str, bank_name: str,
                   account_number: str = "", account_type: str = "checking",
                   currency: str = "TRY") -> int:
    """Validate and create a bank account. Returns the new account id."""
    errors = validate_account(name, bank_name, account_type)
    if errors:
        raise ValueError("\n".join(errors))
    return bank_account.create(conn, name.strip(), bank_name.strip(),
                               account_number.strip(), account_type, currency.strip())


def get_all_accounts(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return all bank accounts."""
    return bank_account.get_all(conn)


def get_account(conn: sqlite3.Connection, account_id: int) -> sqlite3.Row | None:
    """Return a single account by id."""
    return bank_account.get_by_id(conn, account_id)


def update_account(conn: sqlite3.Connection, account_id: int, **fields) -> None:
    """Validate and update account fields."""
    name = fields.get("name")
    bank_name = fields.get("bank_name")
    account_type = fields.get("account_type")
    if name is not None and not name.strip():
        raise ValueError("Account name is required.")
    if bank_name is not None and not bank_name.strip():
        raise ValueError("Bank name is required.")
    if account_type is not None and account_type not in _VALID_TYPES:
        raise ValueError(f"Account type must be one of: {', '.join(sorted(_VALID_TYPES))}.")
    bank_account.update(conn, account_id, **fields)


def delete_account(conn: sqlite3.Connection, account_id: int) -> None:
    """Delete a bank account."""
    bank_account.delete(conn, account_id)


def get_balance(conn: sqlite3.Connection, account_id: int) -> float:
    """Get the calculated balance for an account."""
    return bank_account.get_balance(conn, account_id)
