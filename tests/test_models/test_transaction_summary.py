"""Tests for transaction summary queries."""

from accounting_app.models import bank_account, transaction


def _seed_data(db_conn):
    acct_id = bank_account.create(db_conn, "Main", "Bank")
    transaction.create(db_conn, acct_id, "2024-03-01", 5000, "income", "Salary")
    transaction.create(db_conn, acct_id, "2024-03-05", 1200, "expense", "Rent")
    transaction.create(db_conn, acct_id, "2024-03-10", 300, "expense", "Utilities")
    transaction.create(db_conn, acct_id, "2024-04-01", 5000, "income", "Salary")
    return acct_id


def test_monthly_summary(db_conn):
    _seed_data(db_conn)
    s = transaction.get_monthly_summary(db_conn, 2024, 3)
    assert s["total_income"] == 5000.0
    assert s["total_expenses"] == 1500.0
    assert s["net"] == 3500.0


def test_monthly_summary_empty(db_conn):
    s = transaction.get_monthly_summary(db_conn, 2024, 1)
    assert s["total_income"] == 0.0
    assert s["total_expenses"] == 0.0
    assert s["net"] == 0.0


def test_yearly_summary(db_conn):
    _seed_data(db_conn)
    yearly = transaction.get_yearly_summary(db_conn, 2024)
    assert len(yearly) == 12
    march = yearly[2]  # index 2 = month 3
    assert march["income"] == 5000.0
    assert march["expenses"] == 1500.0
    april = yearly[3]
    assert april["income"] == 5000.0
    assert april["expenses"] == 0.0


def test_monthly_by_category(db_conn):
    _seed_data(db_conn)
    rows = transaction.get_monthly_by_category(db_conn, 2024, 3)
    assert len(rows) >= 1  # at least uncategorized groups
