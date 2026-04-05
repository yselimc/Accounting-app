"""CSV import wizard with 4 steps: file select, column mapping, preview, import."""

import csv
import sqlite3
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from accounting_app.models import bank_account
from accounting_app.services.csv_importer import (
    check_duplicates,
    import_transactions,
    parse_csv,
)
from accounting_app.services.pdf_importer import parse_pdf


class ImportWizard(QDialog):
    """4-step CSV import wizard."""

    def __init__(self, conn: sqlite3.Connection, parent=None) -> None:
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle("Import Statement")
        self.setMinimumSize(700, 500)

        self.parsed_rows: list[dict] = []
        self.csv_headers: list[str] = []
        self.file_path = ""
        self.file_type = "csv"  # "csv" or "pdf"

        layout = QVBoxLayout(self)

        self.stack = QStackedWidget()
        self._build_step1()
        self._build_step2()
        self._build_step3()
        self._build_step4()
        layout.addWidget(self.stack)

        # Navigation buttons
        nav = QHBoxLayout()
        self.back_btn = QPushButton("Back")
        self.next_btn = QPushButton("Next")
        self.back_btn.clicked.connect(self._go_back)
        self.next_btn.clicked.connect(self._go_next)
        nav.addStretch()
        nav.addWidget(self.back_btn)
        nav.addWidget(self.next_btn)
        layout.addLayout(nav)

        self._update_buttons()

    # ---- Step 1: File & Account Selection ----
    def _build_step1(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("<h3>Step 1: Select File and Account</h3>"))

        form = QFormLayout()

        # File type selector
        self.file_type_combo = QComboBox()
        self.file_type_combo.addItems(["CSV", "PDF"])
        self.file_type_combo.currentTextChanged.connect(self._on_file_type_changed)
        form.addRow("File Type:", self.file_type_combo)

        file_row = QHBoxLayout()
        self.file_edit = QLineEdit()
        self.file_edit.setReadOnly(True)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_file)
        file_row.addWidget(self.file_edit)
        file_row.addWidget(browse_btn)
        form.addRow("File:", file_row)

        self.account_combo = QComboBox()
        for acct in bank_account.get_all(self.conn):
            self.account_combo.addItem(acct["name"], acct["id"])
        form.addRow("Target Account:", self.account_combo)

        self.delimiter_edit = QLineEdit(",")
        self.delimiter_edit.setMaximumWidth(60)
        form.addRow("Delimiter:", self.delimiter_edit)

        self.date_format_edit = QLineEdit("%Y-%m-%d")
        form.addRow("Date Format:", self.date_format_edit)

        layout.addLayout(form)
        layout.addStretch()
        self.stack.addWidget(page)

    def _on_file_type_changed(self, text: str) -> None:
        self.file_type = text.lower()
        is_csv = self.file_type == "csv"
        self.delimiter_edit.setEnabled(is_csv)
        self.date_format_edit.setEnabled(True)
        if not is_csv:
            self.date_format_edit.setText("%d/%m/%Y")

    def _browse_file(self) -> None:
        if self.file_type == "pdf":
            filter_str = "PDF Files (*.pdf);;All Files (*)"
        else:
            filter_str = "CSV Files (*.csv);;All Files (*)"
        path, _ = QFileDialog.getOpenFileName(self, "Select File", "", filter_str)
        if path:
            self.file_edit.setText(path)
            self.file_path = path
            if self.file_type == "csv":
                self._read_csv_headers()

    def _read_csv_headers(self) -> None:
        try:
            delimiter = self.delimiter_edit.text() or ","
            with open(self.file_path, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f, delimiter=delimiter)
                self.csv_headers = reader.fieldnames or []
        except Exception:
            self.csv_headers = []

    # ---- Step 2: Column Mapping ----
    def _build_step2(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("<h3>Step 2: Map Columns</h3>"))

        form = QFormLayout()
        self.map_date = QComboBox()
        self.map_desc = QComboBox()
        self.map_amount = QComboBox()
        self.map_type = QComboBox()

        form.addRow("Date Column:", self.map_date)
        form.addRow("Description Column:", self.map_desc)
        form.addRow("Amount Column:", self.map_amount)
        form.addRow("Type Column (optional):", self.map_type)

        layout.addLayout(form)
        layout.addStretch()
        self.stack.addWidget(page)

    def _populate_mapping_combos(self) -> None:
        for combo in (self.map_date, self.map_desc, self.map_amount, self.map_type):
            combo.clear()
        self.map_type.addItem("(Auto-detect from sign)", "")
        for header in self.csv_headers:
            self.map_date.addItem(header)
            self.map_desc.addItem(header)
            self.map_amount.addItem(header)
            self.map_type.addItem(header)
        # Auto-select likely columns
        for i, h in enumerate(self.csv_headers):
            hl = h.lower()
            if "date" in hl:
                self.map_date.setCurrentIndex(i)
            if "desc" in hl or "detail" in hl or "narr" in hl:
                self.map_desc.setCurrentIndex(i)
            if "amount" in hl or "tutar" in hl:
                self.map_amount.setCurrentIndex(i)

    # ---- Step 3: Preview ----
    def _build_step3(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("<h3>Step 3: Preview Transactions</h3>"))
        self.dup_label = QLabel("")
        layout.addWidget(self.dup_label)

        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(5)
        self.preview_table.setHorizontalHeaderLabels(
            ["Date", "Description", "Amount", "Type", "Duplicate?"]
        )
        self.preview_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.preview_table)
        self.stack.addWidget(page)

    def _populate_preview(self) -> None:
        mapping = {
            "date": self.map_date.currentText(),
            "description": self.map_desc.currentText(),
            "amount": self.map_amount.currentText(),
        }
        type_col = self.map_type.currentText()
        if type_col and type_col != "(Auto-detect from sign)":
            mapping["type"] = type_col

        self.parsed_rows = parse_csv(
            self.file_path, mapping,
            date_format=self.date_format_edit.text() or "%Y-%m-%d",
            delimiter=self.delimiter_edit.text() or ",",
        )
        self.parsed_rows = check_duplicates(self.conn, self.parsed_rows)

        dup_count = sum(1 for r in self.parsed_rows if r["is_duplicate"])
        self.dup_label.setText(
            f"Found {len(self.parsed_rows)} transactions, {dup_count} duplicates (shown in red)."
        )

        self.preview_table.setRowCount(len(self.parsed_rows))
        for row, txn in enumerate(self.parsed_rows):
            items = [
                txn["date"],
                txn["description"],
                f"{txn['amount']:.2f}",
                txn["transaction_type"],
                "Yes" if txn["is_duplicate"] else "No",
            ]
            for col, val in enumerate(items):
                item = QTableWidgetItem(val)
                if txn["is_duplicate"]:
                    item.setBackground(QColor(255, 200, 200))
                self.preview_table.setItem(row, col, item)

    def _populate_preview_pdf(self) -> None:
        """Parse PDF and populate preview table."""
        try:
            self.parsed_rows = parse_pdf(
                self.file_path,
                date_format=self.date_format_edit.text() or "%d/%m/%Y",
            )
        except Exception as e:
            QMessageBox.warning(self, "PDF Error", f"Failed to parse PDF:\n{e}")
            self.parsed_rows = []
            return

        self.parsed_rows = check_duplicates(self.conn, self.parsed_rows)

        dup_count = sum(1 for r in self.parsed_rows if r["is_duplicate"])
        self.dup_label.setText(
            f"Found {len(self.parsed_rows)} transactions, {dup_count} duplicates (shown in red)."
        )

        self.preview_table.setRowCount(len(self.parsed_rows))
        for row, txn in enumerate(self.parsed_rows):
            items = [
                txn["date"],
                txn["description"],
                f"{txn['amount']:.2f}",
                txn["transaction_type"],
                "Yes" if txn["is_duplicate"] else "No",
            ]
            for col, val in enumerate(items):
                item = QTableWidgetItem(val)
                if txn["is_duplicate"]:
                    item.setBackground(QColor(255, 200, 200))
                self.preview_table.setItem(row, col, item)

    # ---- Step 4: Import ----
    def _build_step4(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("<h3>Step 4: Import Complete</h3>"))
        self.result_label = QLabel("")
        self.result_label.setStyleSheet("font-size: 16px;")
        layout.addWidget(self.result_label)
        layout.addStretch()
        self.stack.addWidget(page)

    def _do_import(self) -> None:
        account_id = self.account_combo.currentData()
        if account_id is None:
            QMessageBox.warning(self, "Error", "No account selected.")
            return
        imported, skipped = import_transactions(self.conn, account_id, self.parsed_rows)
        self.result_label.setText(
            f"Imported: {imported} transactions\nSkipped (duplicates): {skipped}"
        )

    # ---- Navigation ----
    def _go_back(self) -> None:
        idx = self.stack.currentIndex()
        if idx == 2 and self.file_type == "pdf":
            # PDF: skip column mapping, go back to step 1
            self.stack.setCurrentIndex(0)
        elif idx > 0:
            self.stack.setCurrentIndex(idx - 1)
        self._update_buttons()

    def _go_next(self) -> None:
        idx = self.stack.currentIndex()
        if idx == 0:
            if not self.file_path:
                QMessageBox.warning(self, "Error", "Please select a file.")
                return
            if self.account_combo.currentData() is None:
                QMessageBox.warning(self, "Error", "Please add a bank account first.")
                return
            if self.file_type == "csv":
                self._read_csv_headers()
                self._populate_mapping_combos()
            else:
                # PDF: skip column mapping, go straight to preview
                self._populate_preview_pdf()
                self.stack.setCurrentIndex(2)
                self._update_buttons()
                return
        elif idx == 1:
            self._populate_preview()
        elif idx == 2:
            self._do_import()
        elif idx == 3:
            self.accept()
            return

        if idx < 3:
            self.stack.setCurrentIndex(idx + 1)
        self._update_buttons()

    def _update_buttons(self) -> None:
        idx = self.stack.currentIndex()
        self.back_btn.setEnabled(idx > 0 and idx < 3)
        self.next_btn.setText("Done" if idx == 3 else "Next")
