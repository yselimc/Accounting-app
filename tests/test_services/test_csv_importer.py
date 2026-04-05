"""Tests for CSV importer service."""

from pathlib import Path

from accounting_app.models import bank_account
from accounting_app.services.csv_importer import (
    check_duplicates,
    import_transactions,
    parse_csv,
)


def _write_csv(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "test.csv"
    p.write_text(content, encoding="utf-8")
    return p


def test_parse_csv(tmp_path):
    csv_content = "Date,Description,Amount\n2024-01-01,Salary,5000\n2024-01-02,Rent,-1200\n"
    path = _write_csv(tmp_path, csv_content)
    mapping = {"date": "Date", "description": "Description", "amount": "Amount"}
    rows = parse_csv(path, mapping)
    assert len(rows) == 2
    assert rows[0]["transaction_type"] == "income"
    assert rows[0]["amount"] == 5000.0
    assert rows[1]["transaction_type"] == "expense"
    assert rows[1]["amount"] == 1200.0


def test_duplicate_detection(tmp_path, db_conn):
    csv_content = "Date,Description,Amount\n2024-01-01,Salary,5000\n"
    path = _write_csv(tmp_path, csv_content)
    mapping = {"date": "Date", "description": "Description", "amount": "Amount"}
    rows = parse_csv(path, mapping)

    acct_id = bank_account.create(db_conn, "Test", "Bank")
    rows = check_duplicates(db_conn, rows)
    assert rows[0]["is_duplicate"] is False

    import_transactions(db_conn, acct_id, rows)

    # Parse again and check duplicates
    rows2 = parse_csv(path, mapping)
    rows2 = check_duplicates(db_conn, rows2)
    assert rows2[0]["is_duplicate"] is True


def test_import_transactions(tmp_path, db_conn):
    csv_content = "Date,Description,Amount\n2024-01-01,A,100\n2024-01-02,B,200\n"
    path = _write_csv(tmp_path, csv_content)
    mapping = {"date": "Date", "description": "Description", "amount": "Amount"}
    rows = parse_csv(path, mapping)
    rows = check_duplicates(db_conn, rows)

    acct_id = bank_account.create(db_conn, "Test", "Bank")
    imported, skipped = import_transactions(db_conn, acct_id, rows)
    assert imported == 2
    assert skipped == 0
