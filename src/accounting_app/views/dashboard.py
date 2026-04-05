"""Dashboard view with monthly summary, charts, and category breakdown."""

import sqlite3
from datetime import date

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from accounting_app.models.transaction import (
    get_monthly_by_category,
    get_monthly_summary,
    get_yearly_summary,
)
from accounting_app.utils.formatting import format_currency

_MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


class StatCard(QFrame):
    """A simple stat display card."""

    def __init__(self, title: str, value: str = "₺0.00", color: str = "#333") -> None:
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            "StatCard { background: white; border: 1px solid #ddd; border-radius: 8px; padding: 16px; }"
        )
        layout = QVBoxLayout(self)
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("font-size: 12px; color: #888;")
        self.value_label = QLabel(value)
        self.value_label.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {color};")
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_value(self, text: str) -> None:
        self.value_label.setText(text)


class DashboardView(QWidget):
    """Dashboard with monthly stats, yearly chart, and category breakdown."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__()
        self.conn = conn

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Top bar: month/year selector + export buttons
        top_bar = QHBoxLayout()

        top_bar.addWidget(QLabel("Month:"))
        self.month_combo = QComboBox()
        self.month_combo.addItems(_MONTHS)
        self.month_combo.setCurrentIndex(date.today().month - 1)
        top_bar.addWidget(self.month_combo)

        top_bar.addWidget(QLabel("Year:"))
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2000, 2100)
        self.year_spin.setValue(date.today().year)
        top_bar.addWidget(self.year_spin)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh)
        top_bar.addWidget(refresh_btn)

        top_bar.addStretch()

        self.export_xlsx_btn = QPushButton("Export XLSX")
        self.export_pdf_btn = QPushButton("Export PDF")
        self.export_xlsx_btn.clicked.connect(self._export_xlsx)
        self.export_pdf_btn.clicked.connect(self._export_pdf)
        top_bar.addWidget(self.export_xlsx_btn)
        top_bar.addWidget(self.export_pdf_btn)

        layout.addLayout(top_bar)

        # Stat cards
        cards_layout = QHBoxLayout()
        self.income_card = StatCard("Total Income", color="#27ae60")
        self.expense_card = StatCard("Total Expenses", color="#e74c3c")
        self.net_card = StatCard("Net Revenue", color="#2980b9")
        cards_layout.addWidget(self.income_card)
        cards_layout.addWidget(self.expense_card)
        cards_layout.addWidget(self.net_card)
        layout.addLayout(cards_layout)

        # Chart
        self.figure = Figure(figsize=(8, 3), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)
        layout.addWidget(self.canvas)

        # Category breakdown table
        layout.addWidget(QLabel("Category Breakdown:"))
        self.cat_table = QTableWidget()
        self.cat_table.setColumnCount(3)
        self.cat_table.setHorizontalHeaderLabels(["Category", "Type", "Amount"])
        self.cat_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.cat_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.cat_table)

        self.refresh()

    def _selected_year(self) -> int:
        return self.year_spin.value()

    def _selected_month(self) -> int:
        return self.month_combo.currentIndex() + 1

    def refresh(self) -> None:
        """Reload all dashboard data."""
        year = self._selected_year()
        month = self._selected_month()

        # Update stat cards
        summary = get_monthly_summary(self.conn, year, month)
        self.income_card.set_value(format_currency(summary["total_income"]))
        self.expense_card.set_value(format_currency(summary["total_expenses"]))
        net = summary["net"]
        color = "#27ae60" if net >= 0 else "#e74c3c"
        self.net_card.value_label.setStyleSheet(
            f"font-size: 22px; font-weight: bold; color: {color};"
        )
        self.net_card.set_value(format_currency(net))

        # Update chart
        self._update_chart(year)

        # Update category table
        self._update_category_table(year, month)

    def _update_chart(self, year: int) -> None:
        """Draw a bar chart of monthly income vs expenses for the year."""
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        yearly = get_yearly_summary(self.conn, year)
        months = [_MONTHS[d["month"] - 1][:3] for d in yearly]
        incomes = [d["income"] for d in yearly]
        expenses = [d["expenses"] for d in yearly]

        x = range(len(months))
        width = 0.35
        ax.bar([i - width / 2 for i in x], incomes, width, label="Income", color="#27ae60")
        ax.bar([i + width / 2 for i in x], expenses, width, label="Expenses", color="#e74c3c")
        ax.set_xticks(list(x))
        ax.set_xticklabels(months, fontsize=8)
        ax.set_title(f"Monthly Income vs Expenses — {year}", fontsize=10)
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)
        self.figure.tight_layout()
        self.canvas.draw()

    def _update_category_table(self, year: int, month: int) -> None:
        """Populate the category breakdown table."""
        rows = get_monthly_by_category(self.conn, year, month)
        self.cat_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            cat_name = row["category_name"] or "(Uncategorized)"
            self.cat_table.setItem(i, 0, QTableWidgetItem(cat_name))
            self.cat_table.setItem(i, 1, QTableWidgetItem(row["transaction_type"]))
            self.cat_table.setItem(i, 2, QTableWidgetItem(format_currency(row["total"])))

    def _export_xlsx(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export XLSX", f"summary_{self._selected_year()}_{self._selected_month():02d}.xlsx",
            "Excel Files (*.xlsx)",
        )
        if path:
            try:
                from accounting_app.services.report_exporter import export_xlsx
                export_xlsx(self.conn, self._selected_year(), self._selected_month(), path)
                QMessageBox.information(self, "Export", f"XLSX exported to:\n{path}")
            except Exception as e:
                QMessageBox.warning(self, "Export Error", str(e))

    def _export_pdf(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export PDF", f"summary_{self._selected_year()}_{self._selected_month():02d}.pdf",
            "PDF Files (*.pdf)",
        )
        if path:
            try:
                from accounting_app.services.report_exporter import export_pdf
                export_pdf(self.conn, self._selected_year(), self._selected_month(), path)
                QMessageBox.information(self, "Export", f"PDF exported to:\n{path}")
            except Exception as e:
                QMessageBox.warning(self, "Export Error", str(e))
