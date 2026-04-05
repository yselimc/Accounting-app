"""Tests for bank account repository."""

from accounting_app.models import bank_account


def test_create_and_get(db_conn):
    acct_id = bank_account.create(db_conn, "Main", "Ziraat", "TR123", "checking")
    row = bank_account.get_by_id(db_conn, acct_id)
    assert row["name"] == "Main"
    assert row["bank_name"] == "Ziraat"


def test_get_all(db_conn):
    bank_account.create(db_conn, "B", "Bank B", "2")
    bank_account.create(db_conn, "A", "Bank A", "1")
    rows = bank_account.get_all(db_conn)
    assert len(rows) == 2
    assert rows[0]["name"] == "A"


def test_update(db_conn):
    acct_id = bank_account.create(db_conn, "Old", "Bank", "123")
    bank_account.update(db_conn, acct_id, name="New")
    row = bank_account.get_by_id(db_conn, acct_id)
    assert row["name"] == "New"


def test_delete(db_conn):
    acct_id = bank_account.create(db_conn, "Del", "Bank", "456")
    bank_account.delete(db_conn, acct_id)
    assert bank_account.get_by_id(db_conn, acct_id) is None


def test_balance(db_conn):
    from accounting_app.models import transaction

    acct_id = bank_account.create(db_conn, "Test", "Bank", "789")
    transaction.create(db_conn, acct_id, "2024-01-01", 1000, "income")
    transaction.create(db_conn, acct_id, "2024-01-02", 300, "expense")
    assert bank_account.get_balance(db_conn, acct_id) == 700.0
