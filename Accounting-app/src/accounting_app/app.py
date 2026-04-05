"""QApplication setup and main window launch."""

import sys

from PyQt6.QtWidgets import QApplication

from accounting_app.database import get_connection, init_db
from accounting_app.views.main_window import MainWindow


def main() -> None:
    """Initialize the database, create the app, and show the main window."""
    app = QApplication(sys.argv)
    app.setApplicationName("Accounting App")
    app.setStyle("Fusion")

    conn = get_connection()
    init_db(conn)

    window = MainWindow(conn)
    window.show()

    sys.exit(app.exec())
