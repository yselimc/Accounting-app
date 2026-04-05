# Accounting-app

A PyQt6 desktop accounting application for small business financial management. Tracks bank accounts, monthly income/expenses, employee salaries, invoices, material costs, and calculates dynamic selling prices.

## Tech Stack

- **Language**: Python 3.12+
- **GUI**: PyQt6
- **Database**: SQLite (sqlite3 stdlib)
- **PDF Import**: pdfplumber
- **PDF Export**: reportlab
- **CSV/XLSX**: pandas, openpyxl
- **Charts**: matplotlib (embedded via backend_qtagg)
- **Testing**: pytest, pytest-qt

## Project Structure

```
src/accounting_app/
├── app.py              # QApplication setup
├── __main__.py         # Entry point
├── database.py         # SQLite connection, migrations
├── models/             # Data access layer (repository pattern)
├── views/              # PyQt6 widget classes
├── controllers/        # Business logic
├── services/           # CSV/PDF import, invoice generation, price calculator
└── utils/              # Formatting, config helpers
```

## Commands

```bash
pip install -e .              # Install in development mode
python -m accounting_app      # Run the application
pytest                        # Run all tests
pytest tests/test_models/     # Run model tests only
```

## Conventions

- snake_case for all Python identifiers
- Type hints on all function signatures
- All SQL uses parameterized queries (? placeholders, never f-strings)
- Repository pattern: SQL lives in models/ only, never in controllers or views
- Views emit PyQt6 signals; controllers connect signals to model operations
- One module per domain entity in models/, views/, and controllers/

## Agent Notes

- The **frontend-builder** agent handles PyQt6 desktop UI work. Ignore web-specific references (React, Angular, CSS). Apply component architecture and accessibility principles to PyQt6 widgets.
- The **backend-architect** agent handles database schema design and business logic layer.

## Available Agents

cto-orchestrator, project-manager, docs-generator, backend-architect, frontend-builder, system-architect, qa-test-engineer, security-guardian

## Available Skills

git-workflow, code-quality-standards, config-management, structured-logging, read-software-docs, database-patterns, test-pyramid, xlsx, pdf, matplotlib, architecture-diagrams, secrets-management, threat-modeling, dependency-security, auth-patterns

## Reference

See `STATUS.md` for current project state.
See `APPLICATION-PLAN.txt` for the full application plan.
