"""Currency and date formatting helpers."""

from datetime import date, datetime


def format_currency(amount: float, currency: str = "TRY", decimals: int = 2) -> str:
    """Format a numeric amount as a currency string."""
    symbols = {"TRY": "\u20ba", "USD": "$", "EUR": "\u20ac", "GBP": "\u00a3"}
    symbol = symbols.get(currency, currency + " ")
    return f"{symbol}{amount:,.{decimals}f}"


def format_date(d: str | date | datetime, fmt: str = "%d/%m/%Y") -> str:
    """Format a date string or object for display."""
    if isinstance(d, str):
        d = datetime.strptime(d, "%Y-%m-%d").date()
    elif isinstance(d, datetime):
        d = d.date()
    return d.strftime(fmt)


def parse_date(text: str, fmt: str = "%d/%m/%Y") -> date:
    """Parse a display-format date string into a date object."""
    return datetime.strptime(text, fmt).date()
