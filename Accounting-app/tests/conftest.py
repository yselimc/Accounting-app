"""Shared test fixtures."""

import sqlite3
from pathlib import Path

import pytest

from accounting_app.database import init_db


@pytest.fixture
def db_conn(tmp_path: Path) -> sqlite3.Connection:
    """Provide a fresh in-memory database connection for each test."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    init_db(conn)
    return conn
