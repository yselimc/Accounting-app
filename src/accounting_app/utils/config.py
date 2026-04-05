"""Configuration helpers."""

from pathlib import Path

APP_NAME = "Accounting App"
APP_VERSION = "0.1.0"
DATA_DIR = Path.home() / ".accounting_app"


def ensure_data_dir() -> Path:
    """Create and return the application data directory."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR
