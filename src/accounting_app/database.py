"""SQLite database connection manager with schema creation and migration support."""

import os
import sqlite3
from pathlib import Path

DB_DIR = Path.home() / ".accounting_app"
DB_PATH = DB_DIR / "accounting.db"

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bank_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    bank_name TEXT NOT NULL,
    account_number TEXT,
    account_type TEXT CHECK(account_type IN ('checking', 'savings', 'business')),
    currency TEXT DEFAULT 'TRY',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    type TEXT CHECK(type IN ('income', 'expense', 'both')),
    parent_id INTEGER REFERENCES categories(id)
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL REFERENCES bank_accounts(id),
    date DATE NOT NULL,
    description TEXT,
    amount REAL NOT NULL,
    category_id INTEGER REFERENCES categories(id),
    transaction_type TEXT NOT NULL CHECK(transaction_type IN ('income', 'expense')),
    reference TEXT,
    import_hash TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT,
    start_date DATE,
    base_salary REAL NOT NULL,
    payment_frequency TEXT DEFAULT 'monthly',
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS salary_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    payment_date DATE NOT NULL,
    amount REAL NOT NULL,
    period_start DATE,
    period_end DATE,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    address TEXT,
    tax_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT UNIQUE NOT NULL,
    customer_id INTEGER REFERENCES customers(id),
    issue_date DATE NOT NULL,
    due_date DATE,
    status TEXT DEFAULT 'draft' CHECK(status IN ('draft', 'sent', 'paid', 'overdue')),
    subtotal REAL,
    tax_rate REAL DEFAULT 0.0,
    tax_amount REAL,
    total REAL,
    notes TEXT,
    linked_transaction_id INTEGER REFERENCES transactions(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS invoice_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL,
    total REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    supplier TEXT,
    unit TEXT,
    current_unit_price REAL NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS material_purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    material_id INTEGER NOT NULL REFERENCES materials(id),
    purchase_date DATE NOT NULL,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL,
    total_cost REAL NOT NULL,
    supplier TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS import_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL REFERENCES bank_accounts(id),
    file_type TEXT CHECK(file_type IN ('csv', 'pdf')),
    column_mapping TEXT,
    date_format TEXT,
    delimiter TEXT DEFAULT ','
);
"""

_DEFAULT_SETTINGS = {
    "company_name": "",
    "company_address": "",
    "tax_id": "",
    "default_currency": "TRY",
    "profit_percentage": "20",
    "invoice_prefix": "INV",
    "invoice_next_number": "1",
}


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Get a SQLite connection with WAL mode and foreign keys enabled."""
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create all tables and seed default settings if they don't exist."""
    conn.executescript(_SCHEMA_SQL)

    for key, value in _DEFAULT_SETTINGS.items():
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            (key, value),
        )
    conn.commit()

    # Set file permissions to user-only on Unix
    db_path = conn.execute("PRAGMA database_list").fetchone()[2]
    if db_path and os.name != "nt":
        try:
            os.chmod(db_path, 0o600)
        except OSError:
            pass
