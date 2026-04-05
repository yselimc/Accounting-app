"""Export monthly summaries to XLSX and PDF."""

import sqlite3
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from accounting_app.models.transaction import (
    get_monthly_by_category,
    get_monthly_summary,
    get_yearly_summary,
)
from accounting_app.models.settings import get as get_setting

_MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def export_xlsx(conn: sqlite3.Connection, year: int, month: int,
                file_path: str | Path) -> None:
    """Export monthly summary to an XLSX file."""
    summary = get_monthly_summary(conn, year, month)
    categories = get_monthly_by_category(conn, year, month)
    yearly = get_yearly_summary(conn, year)

    with pd.ExcelWriter(str(file_path), engine="openpyxl") as writer:
        # Summary sheet
        summary_df = pd.DataFrame([{
            "Month": f"{_MONTHS[month - 1]} {year}",
            "Total Income": summary["total_income"],
            "Total Expenses": summary["total_expenses"],
            "Net Revenue": summary["net"],
        }])
        summary_df.to_excel(writer, sheet_name="Summary", index=False)

        # Category breakdown sheet
        if categories:
            cat_data = [{
                "Category": row["category_name"] or "(Uncategorized)",
                "Type": row["transaction_type"],
                "Amount": row["total"],
            } for row in categories]
            cat_df = pd.DataFrame(cat_data)
            cat_df.to_excel(writer, sheet_name="By Category", index=False)

        # Yearly overview sheet
        yearly_data = [{
            "Month": _MONTHS[d["month"] - 1],
            "Income": d["income"],
            "Expenses": d["expenses"],
            "Net": d["income"] - d["expenses"],
        } for d in yearly]
        yearly_df = pd.DataFrame(yearly_data)
        yearly_df.to_excel(writer, sheet_name="Yearly Overview", index=False)


def export_pdf(conn: sqlite3.Connection, year: int, month: int,
               file_path: str | Path) -> None:
    """Export monthly summary to a PDF file."""
    summary = get_monthly_summary(conn, year, month)
    categories = get_monthly_by_category(conn, year, month)
    company = get_setting(conn, "company_name", "Company")

    doc = SimpleDocTemplate(str(file_path), pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title = f"{company} — Financial Summary"
    elements.append(Paragraph(title, styles["Title"]))
    elements.append(Paragraph(f"{_MONTHS[month - 1]} {year}", styles["Heading2"]))
    elements.append(Spacer(1, 10 * mm))

    # Summary table
    summary_data = [
        ["Metric", "Amount"],
        ["Total Income", f"{summary['total_income']:,.2f}"],
        ["Total Expenses", f"{summary['total_expenses']:,.2f}"],
        ["Net Revenue", f"{summary['net']:,.2f}"],
    ]
    t = Table(summary_data, colWidths=[200, 150])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 10 * mm))

    # Category breakdown
    if categories:
        elements.append(Paragraph("Category Breakdown", styles["Heading3"]))
        cat_data = [["Category", "Type", "Amount"]]
        for row in categories:
            cat_data.append([
                row["category_name"] or "(Uncategorized)",
                row["transaction_type"],
                f"{row['total']:,.2f}",
            ])
        ct = Table(cat_data, colWidths=[180, 100, 120])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ]))
        elements.append(ct)

    doc.build(elements)
