"""CSV file parser and transaction importer with duplicate detection."""

import csv
import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path

from accounting_app.models import transaction


def parse_csv(file_path: str | Path, column_mapping: dict[str, str],
              date_format: str = "%Y-%m-%d",
              delimiter: str = ",") -> list[dict]:
    """Parse a CSV file and return a list of transaction dicts.

    column_mapping maps our field names to CSV column headers:
        {"date": "Date", "description": "Details", "amount": "Amount"}
    Optional keys: "type" (income/expense column).
    """
    rows = []
    with open(file_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for record in reader:
            try:
                raw_date = record[column_mapping["date"]].strip()
                date_val = datetime.strptime(raw_date, date_format).strftime("%Y-%m-%d")
            except (KeyError, ValueError):
                continue

            desc = record.get(column_mapping.get("description", ""), "").strip()

            try:
                amount_str = record[column_mapping["amount"]].strip()
                amount_str = amount_str.replace(",", "").replace(" ", "")
                amount = float(amount_str)
            except (KeyError, ValueError):
                continue

            # Determine type: explicit column, or infer from sign
            txn_type = "expense"
            type_col = column_mapping.get("type")
            if type_col and type_col in record:
                val = record[type_col].strip().lower()
                if val in ("income", "credit", "cr"):
                    txn_type = "income"
            elif amount > 0:
                txn_type = "income"

            amount = abs(amount)
            if amount == 0:
                continue

            rows.append({
                "date": date_val,
                "description": desc,
                "amount": amount,
                "transaction_type": txn_type,
            })
    return rows


def compute_hash(date: str, amount: float, description: str) -> str:
    """Compute import hash for duplicate detection."""
    raw = f"{date}|{amount}|{description}"
    return hashlib.sha256(raw.encode()).hexdigest()


def check_duplicates(conn: sqlite3.Connection,
                     rows: list[dict]) -> list[dict]:
    """Mark each row with 'is_duplicate' flag."""
    for row in rows:
        h = compute_hash(row["date"], row["amount"], row["description"])
        row["import_hash"] = h
        row["is_duplicate"] = transaction.hash_exists(conn, h)
    return rows


def import_transactions(conn: sqlite3.Connection, account_id: int,
                        rows: list[dict]) -> tuple[int, int]:
    """Import non-duplicate rows. Returns (imported_count, skipped_count)."""
    imported = 0
    skipped = 0
    for row in rows:
        if row.get("is_duplicate", False):
            skipped += 1
            continue
        transaction.create(
            conn, account_id,
            date=row["date"],
            amount=row["amount"],
            transaction_type=row["transaction_type"],
            description=row.get("description", ""),
            import_hash=row.get("import_hash"),
        )
        imported += 1
    return imported, skipped
