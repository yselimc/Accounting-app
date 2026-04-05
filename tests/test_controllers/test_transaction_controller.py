"""Tests for transaction controller."""

import pytest

from accounting_app.controllers.transaction_controller import (
    create_transaction,
    delete_transaction,
    get_transactions,
    update_transaction,
)
from accounting_app.models import bank_account


def test_create_transaction(db_conn):
    acct_id = bank_account.create(db_conn, "Test", "Bank")
    txn_id = create_transaction(db_conn, acct_id, "2024-01-15", 100.0, "income", "Salary")
    txns = get_transactions(db_conn)
    assert len(txns) == 1
    assert txns[0]["description"] == "Salary"


def test_create_transaction_validation(db_conn):
    acct_id = bank_account.create(db_conn, "Test", "Bank")
    with pytest.raises(ValueError, match="Amount must be greater"):
        create_transaction(db_conn, acct_id, "2024-01-15", -10, "income")
    with pytest.raises(ValueError, match="Date must be"):
        create_transaction(db_conn, acct_id, "bad-date", 100, "income")
    with pytest.raises(ValueError, match="Transaction type"):
        create_transaction(db_conn, acct_id, "2024-01-15", 100, "invalid")


def test_filter_transactions(db_conn):
    acct_id = bank_account.create(db_conn, "Test", "Bank")
    create_transaction(db_conn, acct_id, "2024-01-01", 100, "income")
    create_transaction(db_conn, acct_id, "2024-01-15", 50, "expense")

    income_only = get_transactions(db_conn, transaction_type="income")
    assert len(income_only) == 1
    assert income_only[0]["amount"] == 100.0


def test_delete_transaction(db_conn):
    acct_id = bank_account.create(db_conn, "Test", "Bank")
    txn_id = create_transaction(db_conn, acct_id, "2024-01-01", 100, "income")
    delete_transaction(db_conn, txn_id)
    assert len(get_transactions(db_conn)) == 0
