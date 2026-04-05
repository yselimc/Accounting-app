"""Bank accounts list view with add/edit/delete functionality."""

import sqlite3

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from accounting_app.controllers.account_controller import (
    create_account,
    delete_account,
    get_all_accounts,
    get_balance,
    update_account,
)
from accounting_app.utils.formatting import format_currency


class AccountDialog(QDialog):
    """Dialog for adding or editing a bank account."""

    def __init__(self, parent=None, account=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Account" if account else "Add Account")
        self.setMinimumWidth(380)

        layout = QFormLayout(self)

        self.name_edit = QLineEdit()
        self.bank_edit = QLineEdit()
        self.number_edit = QLineEdit()
        self.type_combo = QComboBox()
        self.type_combo.addItems(["checking", "savings", "business"])
        self.currency_edit = QLineEdit("TRY")

        layout.addRow("Account Name:", self.name_edit)
        layout.addRow("Bank Name:", self.bank_edit)
        layout.addRow("Account Number:", self.number_edit)
        layout.addRow("Account Type:", self.type_combo)
        layout.addRow("Currency:", self.currency_edit)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        cancel_btn = QPushButton("Cancel")
        save_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addRow(btn_layout)

        if account:
            self.name_edit.setText(account["name"])
            self.bank_edit.setText(account["bank_name"])
            self.number_edit.setText(account["account_number"] or "")
            self.type_combo.setCurrentText(account["account_type"] or "checking")
            self.currency_edit.setText(account["currency"] or "TRY")

    def get_data(self) -> dict:
        """Return form data as a dictionary."""
        return {
            "name": self.name_edit.text().strip(),
            "bank_name": self.bank_edit.text().strip(),
            "account_number": self.number_edit.text().strip(),
            "account_type": self.type_combo.currentText(),
            "currency": self.currency_edit.text().strip() or "TRY",
        }


class AccountsView(QWidget):
    """Bank accounts list with toolbar for CRUD operations."""

    _COLUMNS = ["Name", "Bank", "Account Number", "Type", "Currency", "Balance"]

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__()
        self.conn = conn

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Toolbar
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("Add Account")
        self.edit_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.delete_btn)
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

        self.refresh()

    def refresh(self) -> None:
        """Reload the account list from the database."""
        accounts = get_all_accounts(self.conn)
        self.table.setRowCount(len(accounts))
        for row, acct in enumerate(accounts):
            balance = get_balance(self.conn, acct["id"])
            currency = acct["currency"] or "TRY"
            values = [
                acct["name"],
                acct["bank_name"],
                acct["account_number"] or "",
                acct["account_type"] or "",
                currency,
                format_currency(balance, currency),
            ]
            for col, val in enumerate(values):
                item = QTableWidgetItem(str(val))
                item.setData(Qt.ItemDataRole.UserRole, acct["id"])
                self.table.setItem(row, col, item)

    def _selected_account_id(self) -> int | None:
        """Return the id of the currently selected account, or None."""
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _on_add(self) -> None:
        dlg = AccountDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()
            try:
                create_account(self.conn, **data)
                self.refresh()
            except ValueError as e:
                QMessageBox.warning(self, "Validation Error", str(e))

    def _on_edit(self) -> None:
        acct_id = self._selected_account_id()
        if acct_id is None:
            QMessageBox.information(self, "Edit", "Please select an account first.")
            return
        from accounting_app.controllers.account_controller import get_account
        acct = get_account(self.conn, acct_id)
        if acct is None:
            return
        dlg = AccountDialog(self, acct)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()
            try:
                update_account(self.conn, acct_id, **data)
                self.refresh()
            except ValueError as e:
                QMessageBox.warning(self, "Validation Error", str(e))

    def _on_delete(self) -> None:
        acct_id = self._selected_account_id()
        if acct_id is None:
            QMessageBox.information(self, "Delete", "Please select an account first.")
            return
        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this account?\nAll its transactions will also be deleted.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            delete_account(self.conn, acct_id)
            self.refresh()
