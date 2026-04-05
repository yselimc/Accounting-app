"""Tests for account controller."""

import pytest

from accounting_app.controllers.account_controller import (
    create_account,
    delete_account,
    get_all_accounts,
    get_balance,
    update_account,
)


def test_create_account(db_conn):
    acct_id = create_account(db_conn, "Main", "Ziraat", "TR123", "checking")
    accounts = get_all_accounts(db_conn)
    assert len(accounts) == 1
    assert accounts[0]["name"] == "Main"


def test_create_account_validation(db_conn):
    with pytest.raises(ValueError, match="Account name is required"):
        create_account(db_conn, "", "Bank")
    with pytest.raises(ValueError, match="Bank name is required"):
        create_account(db_conn, "Name", "")
    with pytest.raises(ValueError, match="Account type must be"):
        create_account(db_conn, "Name", "Bank", account_type="invalid")


def test_update_account(db_conn):
    acct_id = create_account(db_conn, "Old", "Bank")
    update_account(db_conn, acct_id, name="New")
    accounts = get_all_accounts(db_conn)
    assert accounts[0]["name"] == "New"


def test_delete_account(db_conn):
    acct_id = create_account(db_conn, "Del", "Bank")
    delete_account(db_conn, acct_id)
    assert len(get_all_accounts(db_conn)) == 0


def test_balance(db_conn):
    from accounting_app.models import transaction

    acct_id = create_account(db_conn, "Test", "Bank")
    transaction.create(db_conn, acct_id, "2024-01-01", 500, "income")
    transaction.create(db_conn, acct_id, "2024-01-02", 200, "expense")
    assert get_balance(db_conn, acct_id) == 300.0
