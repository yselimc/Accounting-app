"""PDF bank statement parser using pdfplumber."""

from datetime import datetime
from pathlib import Path

import pdfplumber

from accounting_app.services.csv_importer import compute_hash


def parse_pdf(file_path: str | Path, date_format: str = "%d/%m/%Y") -> list[dict]:
    """Extract transactions from a bank statement PDF.

    Attempts to find tables with date, description, and amount columns.
    Returns a list of transaction dicts.
    """
    rows: list[dict] = []

    with pdfplumber.open(str(file_path)) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                if not table or len(table) < 2:
                    continue
                header = [str(c).strip().lower() if c else "" for c in table[0]]
                col_map = _detect_columns(header)
                if col_map is None:
                    continue

                for row_data in table[1:]:
                    parsed = _parse_row(row_data, col_map, date_format)
                    if parsed:
                        rows.append(parsed)

    return rows


def _detect_columns(header: list[str]) -> dict[str, int] | None:
    """Try to detect date, description, and amount column indices from header."""
    date_idx = desc_idx = amount_idx = None

    for i, h in enumerate(header):
        hl = h.lower()
        if date_idx is None and any(k in hl for k in ("date", "tarih", "valör")):
            date_idx = i
        elif desc_idx is None and any(k in hl for k in ("desc", "detail", "açıklama", "narr", "particular")):
            desc_idx = i
        elif amount_idx is None and any(k in hl for k in ("amount", "tutar", "miktar", "balance")):
            amount_idx = i

    if date_idx is not None and amount_idx is not None:
        return {"date": date_idx, "description": desc_idx, "amount": amount_idx}
    return None


def _parse_row(row_data: list, col_map: dict[str, int],
               date_format: str) -> dict | None:
    """Parse a single table row into a transaction dict."""
    try:
        raw_date = str(row_data[col_map["date"]] or "").strip()
        if not raw_date:
            return None
        date_val = datetime.strptime(raw_date, date_format).strftime("%Y-%m-%d")
    except (ValueError, IndexError):
        return None

    desc_idx = col_map.get("description")
    desc = str(row_data[desc_idx] or "").strip() if desc_idx is not None else ""

    try:
        amount_str = str(row_data[col_map["amount"]] or "").strip()
        amount_str = amount_str.replace(",", "").replace(" ", "").replace(".", "", amount_str.count(".") - 1)
        amount = float(amount_str)
    except (ValueError, IndexError):
        return None

    if amount == 0:
        return None

    txn_type = "income" if amount > 0 else "expense"
    amount = abs(amount)

    return {
        "date": date_val,
        "description": desc,
        "amount": amount,
        "transaction_type": txn_type,
        "import_hash": compute_hash(date_val, amount, desc),
        "is_duplicate": False,
    }
