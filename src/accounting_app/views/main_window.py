"""Main application window with sidebar navigation."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from accounting_app.views.accounts_view import AccountsView
from accounting_app.views.dashboard import DashboardView
from accounting_app.views.settings_view import SettingsView
from accounting_app.views.transactions_view import TransactionsView

# Sidebar items: (label, icon_placeholder)
_NAV_ITEMS = [
    "Dashboard",
    "Bank Accounts",
    "Transactions",
    "Employees",
    "Invoices",
    "Materials",
    "Price Calculator",
    "Settings",
]


class MainWindow(QMainWindow):
    """Main window with sidebar navigation and stacked content area."""

    def __init__(self, conn) -> None:
        super().__init__()
        self.conn = conn
        self.setWindowTitle("Accounting App")
        self.setMinimumSize(1000, 650)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(180)
        self.nav_list.setStyleSheet(
            "QListWidget { background: #2c3e50; color: white; border: none; "
            "font-size: 14px; padding-top: 10px; }"
            "QListWidget::item { padding: 12px 16px; }"
            "QListWidget::item:selected { background: #34495e; }"
            "QListWidget::item:hover { background: #3d566e; }"
        )
        for label in _NAV_ITEMS:
            item = QListWidgetItem(label)
            self.nav_list.addItem(item)

        # Content area
        self.stack = QStackedWidget()
        self._build_pages()

        layout.addWidget(self.nav_list)
        layout.addWidget(self.stack, 1)

        self.nav_list.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav_list.setCurrentRow(0)

    def _build_pages(self) -> None:
        """Create a page widget for each navigation item."""
        # Placeholder pages for features not yet implemented
        for label in _NAV_ITEMS:
            if label == "Dashboard":
                page = DashboardView(self.conn)
            elif label == "Bank Accounts":
                page = AccountsView(self.conn)
            elif label == "Transactions":
                page = TransactionsView(self.conn)
            elif label == "Settings":
                page = SettingsView(self.conn)
            else:
                page = self._placeholder(label)
            self.stack.addWidget(page)

    def _placeholder(self, title: str) -> QWidget:
        """Return a placeholder page for an unimplemented section."""
        page = QWidget()
        layout = QVBoxLayout(page)
        lbl = QLabel(f"{title}\n\n(Coming soon)")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size: 20px; color: #888;")
        layout.addWidget(lbl)
        return page
