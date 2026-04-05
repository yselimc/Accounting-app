"""Tests for settings repository."""

from accounting_app.models import settings


def test_default_settings_exist(db_conn):
    val = settings.get(db_conn, "company_name")
    assert val == ""


def test_set_and_get(db_conn):
    settings.set_(db_conn, "company_name", "Acme Corp")
    assert settings.get(db_conn, "company_name") == "Acme Corp"


def test_get_all(db_conn):
    all_settings = settings.get_all(db_conn)
    assert "profit_percentage" in all_settings
    assert all_settings["profit_percentage"] == "20"
