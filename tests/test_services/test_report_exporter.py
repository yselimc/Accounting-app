"""Tests for report exporter service."""

from pathlib import Path

from accounting_app.models import bank_account, transaction
from accounting_app.services.report_exporter import export_pdf, export_xlsx


def _seed(db_conn):
    acct_id = bank_account.create(db_conn, "Main", "Bank")
    transaction.create(db_conn, acct_id, "2024-03-01", 5000, "income", "Salary")
    transaction.create(db_conn, acct_id, "2024-03-05", 1200, "expense", "Rent")


def test_export_xlsx(db_conn, tmp_path):
    _seed(db_conn)
    path = tmp_path / "report.xlsx"
    export_xlsx(db_conn, 2024, 3, path)
    assert path.exists()
    assert path.stat().st_size > 0


def test_export_pdf(db_conn, tmp_path):
    _seed(db_conn)
    path = tmp_path / "report.pdf"
    export_pdf(db_conn, 2024, 3, path)
    assert path.exists()
    assert path.stat().st_size > 0
