"""Settings view for company info and application configuration."""

import sqlite3

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from accounting_app.models import settings as settings_repo


class SettingsView(QWidget):
    """Settings page with company info, invoice config, and profit percentage."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__()
        self.conn = conn

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(24, 24, 24, 24)

        # --- Company Information ---
        company_group = QGroupBox("Company Information")
        company_form = QFormLayout()

        self.company_name = QLineEdit()
        self.company_address = QTextEdit()
        self.company_address.setMaximumHeight(80)
        self.tax_id = QLineEdit()
        self.currency = QLineEdit()

        company_form.addRow("Company Name:", self.company_name)
        company_form.addRow("Address:", self.company_address)
        company_form.addRow("Tax ID:", self.tax_id)
        company_form.addRow("Default Currency:", self.currency)
        company_group.setLayout(company_form)

        # --- Invoice Settings ---
        invoice_group = QGroupBox("Invoice Settings")
        invoice_form = QFormLayout()

        self.invoice_prefix = QLineEdit()
        self.invoice_next_number = QSpinBox()
        self.invoice_next_number.setMinimum(1)
        self.invoice_next_number.setMaximum(999999)

        invoice_form.addRow("Invoice Prefix:", self.invoice_prefix)
        invoice_form.addRow("Next Invoice Number:", self.invoice_next_number)
        invoice_group.setLayout(invoice_form)

        # --- Pricing ---
        pricing_group = QGroupBox("Pricing")
        pricing_form = QFormLayout()

        self.profit_percentage = QSpinBox()
        self.profit_percentage.setMinimum(0)
        self.profit_percentage.setMaximum(500)
        self.profit_percentage.setSuffix(" %")

        pricing_form.addRow("Default Profit Percentage:", self.profit_percentage)
        pricing_group.setLayout(pricing_form)

        # --- Save button ---
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        save_btn = QPushButton("Save Settings")
        save_btn.setFixedWidth(150)
        save_btn.clicked.connect(self._save)
        btn_layout.addWidget(save_btn)

        main_layout.addWidget(company_group)
        main_layout.addWidget(invoice_group)
        main_layout.addWidget(pricing_group)
        main_layout.addLayout(btn_layout)
        main_layout.addStretch()

        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        self._load()

    def _load(self) -> None:
        """Populate form fields from the database."""
        s = settings_repo.get_all(self.conn)
        self.company_name.setText(s.get("company_name", ""))
        self.company_address.setPlainText(s.get("company_address", ""))
        self.tax_id.setText(s.get("tax_id", ""))
        self.currency.setText(s.get("default_currency", "TRY"))
        self.invoice_prefix.setText(s.get("invoice_prefix", "INV"))
        self.invoice_next_number.setValue(int(s.get("invoice_next_number", "1")))
        self.profit_percentage.setValue(int(s.get("profit_percentage", "20")))

    def _save(self) -> None:
        """Persist form values to the database."""
        pairs = {
            "company_name": self.company_name.text().strip(),
            "company_address": self.company_address.toPlainText().strip(),
            "tax_id": self.tax_id.text().strip(),
            "default_currency": self.currency.text().strip() or "TRY",
            "invoice_prefix": self.invoice_prefix.text().strip() or "INV",
            "invoice_next_number": str(self.invoice_next_number.value()),
            "profit_percentage": str(self.profit_percentage.value()),
        }
        for key, value in pairs.items():
            settings_repo.set_(self.conn, key, value)

        QMessageBox.information(self, "Settings", "Settings saved successfully.")
