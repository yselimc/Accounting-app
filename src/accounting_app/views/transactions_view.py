"""Transaction list view with filtering, search, and manual entry."""

import sqlite3

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from accounting_app.controllers.transaction_controller import (
    create_transaction,
    delete_transaction,
    get_transactions,
    update_transaction,
)
from accounting_app.models import bank_account, category as category_repo
from accounting_app.utils.formatting import format_currency, format_date


class TransactionDialog(QDialog):
    """Dialog for adding or editing a transaction."""

    def __init__(self, conn: sqlite3.Connection, parent=None, txn=None) -> None:
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle("Edit Transaction" if txn else "Add Transaction")
        self.setMinimumWidth(420)

        layout = QFormLayout(self)

        # Account selector
        self.account_combo = QComboBox()
        accounts = bank_account.get_all(conn)
        for acct in accounts:
            self.account_combo.addItem(acct["name"], acct["id"])

        # Date
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())

        # Description
        self.desc_edit = QLineEdit()

        # Amount
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0.01, 999_999_999.99)
        self.amount_spin.setDecimals(2)
        self.amount_spin.setPrefix("")

        # Type
        type_layout = QHBoxLayout()
        self.income_radio = QRadioButton("Income")
        self.expense_radio = QRadioButton("Expense")
        self.expense_radio.setChecked(True)
        type_layout.addWidget(self.income_radio)
        type_layout.addWidget(self.expense_radio)

        # Category
        self.category_combo = QComboBox()
        self.category_combo.addItem("(None)", None)
        for cat in category_repo.get_all(conn):
            self.category_combo.addItem(cat["name"], cat["id"])

        # Reference
        self.ref_edit = QLineEdit()

        layout.addRow("Account:", self.account_combo)
        layout.addRow("Date:", self.date_edit)
        layout.addRow("Description:", self.desc_edit)
        layout.addRow("Amount:", self.amount_spin)
        layout.addRow("Type:", type_layout)
        layout.addRow("Category:", self.category_combo)
        layout.addRow("Reference:", self.ref_edit)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        cancel_btn = QPushButton("Cancel")
        save_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addRow(btn_layout)

        if txn:
            # Set account
            idx = self.account_combo.findData(txn["account_id"])
            if idx >= 0:
                self.account_combo.setCurrentIndex(idx)
            self.date_edit.setDate(QDate.fromString(txn["date"], "yyyy-MM-dd"))
            self.desc_edit.setText(txn["description"] or "")
            self.amount_spin.setValue(txn["amount"])
            if txn["transaction_type"] == "income":
                self.income_radio.setChecked(True)
            else:
                self.expense_radio.setChecked(True)
            if txn["category_id"]:
                cat_idx = self.category_combo.findData(txn["category_id"])
                if cat_idx >= 0:
                    self.category_combo.setCurrentIndex(cat_idx)
            self.ref_edit.setText(txn["reference"] or "")

    def get_data(self) -> dict:
        """Return form data as a dictionary."""
        return {
            "account_id": self.account_combo.currentData(),
            "date": self.date_edit.date().toString("yyyy-MM-dd"),
            "description": self.desc_edit.text().strip(),
            "amount": self.amount_spin.value(),
            "transaction_type": "income" if self.income_radio.isChecked() else "expense",
            "category_id": self.category_combo.currentData(),
            "reference": self.ref_edit.text().strip(),
        }


class TransactionsView(QWidget):
    """Transaction list with filters and CRUD toolbar."""

    _COLUMNS = ["Date", "Description", "Amount", "Category", "Account", "Type"]

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__()
        self.conn = conn

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Filter bar
        filter_layout = QHBoxLayout()

        filter_layout.addWidget(QLabel("From:"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        filter_layout.addWidget(self.date_from)

        filter_layout.addWidget(QLabel("To:"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        filter_layout.addWidget(self.date_to)

        filter_layout.addWidget(QLabel("Account:"))
        self.account_filter = QComboBox()
        self.account_filter.addItem("All", None)
        filter_layout.addWidget(self.account_filter)

        filter_layout.addWidget(QLabel("Type:"))
        self.type_filter = QComboBox()
        self.type_filter.addItems(["All", "income", "expense"])
        filter_layout.addWidget(self.type_filter)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search...")
        filter_layout.addWidget(self.search_edit)

        filter_btn = QPushButton("Filter")
        filter_btn.clicked.connect(self.refresh)
        filter_layout.addWidget(filter_btn)

        layout.addLayout(filter_layout)

        # Toolbar
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("Add Transaction")
        self.edit_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        self.import_btn = QPushButton("Import CSV")
        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.delete_btn)
        toolbar.addWidget(self.import_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(len(self._COLUMNS))
        self.table.setHorizontalHeaderLabels(self._COLUMNS)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)

        # Connections
        self.add_btn.clicked.connect(self._on_add)
        self.edit_btn.clicked.connect(self._on_edit)
        self.delete_btn.clicked.connect(self._on_delete)
        self.import_btn.clicked.connect(self._on_import)

        self._refresh_account_filter()
        self.refresh()

    def _refresh_account_filter(self) -> None:
        """Reload accounts in the filter combo."""
        self.account_filter.clear()
        self.account_filter.addItem("All", None)
        for acct in bank_account.get_all(self.conn):
            self.account_filter.addItem(acct["name"], acct["id"])

    def _build_category_map(self) -> dict[int, str]:
        """Build a mapping of category id to name."""
        return {cat["id"]: cat["name"] for cat in category_repo.get_all(self.conn)}

    def _build_account_map(self) -> dict[int, str]:
        """Build a mapping of account id to name."""
        return {acct["id"]: acct["name"] for acct in bank_account.get_all(self.conn)}

    def refresh(self) -> None:
        """Reload the transaction list with current filters."""
        filters = {}
        acct_id = self.account_filter.currentData()
        if acct_id is not None:
            filters["account_id"] = acct_id
        type_val = self.type_filter.currentText()
        if type_val != "All":
            filters["transaction_type"] = type_val
        filters["date_from"] = self.date_from.date().toString("yyyy-MM-dd")
        filters["date_to"] = self.date_to.date().toString("yyyy-MM-dd")
        search = self.search_edit.text().strip()
        if search:
            filters["search"] = search

        txns = get_transactions(self.conn, **filters)
        cat_map = self._build_category_map()
        acct_map = self._build_account_map()

        self.table.setRowCount(len(txns))
        for row, txn in enumerate(txns):
            cat_name = cat_map.get(txn["category_id"], "") if txn["category_id"] else ""
            acct_name = acct_map.get(txn["account_id"], "")
            values = [
                format_date(txn["date"]),
                txn["description"] or "",
                format_currency(txn["amount"]),
                cat_name,
                acct_name,
                txn["transaction_type"],
            ]
            for col, val in enumerate(values):
                item = QTableWidgetItem(str(val))
                item.setData(Qt.ItemDataRole.UserRole, txn["id"])
                if col == 5:  # Type column coloring
                    if val == "income":
                        item.setForeground(Qt.GlobalColor.darkGreen)
                    else:
                        item.setForeground(Qt.GlobalColor.darkRed)
                self.table.setItem(row, col, item)

    def _selected_txn_id(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _on_add(self) -> None:
        dlg = TransactionDialog(self.conn, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()
            try:
                create_transaction(self.conn, **data)
                self.refresh()
            except ValueError as e:
                QMessageBox.warning(self, "Validation Error", str(e))

    def _on_edit(self) -> None:
        txn_id = self._selected_txn_id()
        if txn_id is None:
            QMessageBox.information(self, "Edit", "Please select a transaction first.")
            return
        from accounting_app.models import transaction as txn_repo
        txn = txn_repo.get_by_id(self.conn, txn_id)
        if txn is None:
            return
        dlg = TransactionDialog(self.conn, self, txn)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()
            try:
                update_transaction(self.conn, txn_id, **data)
                self.refresh()
            except ValueError as e:
                QMessageBox.warning(self, "Validation Error", str(e))

    def _on_delete(self) -> None:
        txn_id = self._selected_txn_id()
        if txn_id is None:
            QMessageBox.information(self, "Delete", "Please select a transaction first.")
            return
        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this transaction?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            delete_transaction(self.conn, txn_id)
            self.refresh()

    def _on_import(self) -> None:
        from accounting_app.views.import_wizard import ImportWizard
        wizard = ImportWizard(self.conn, self)
        if wizard.exec() == QDialog.DialogCode.Accepted:
            self._refresh_account_filter()
            self.refresh()
