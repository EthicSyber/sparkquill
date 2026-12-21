---
title: "P5: Expense tracker"
group: "Part 2: Talking to the internet"
summary: A personal expense tracker on SQLite with subcommands, dataclasses, money stored as cents, monthly reports and CSV import and export.
status: outline
---
## What this module will cover

- Designing a small SQLite schema and creating it from Python
- Parameterized queries (and why f-strings in SQL are dangerous)
- Dataclasses for rows, `Decimal` and integer cents for money
- `argparse` subcommands: `add`, `list`, `report`, `import`, `export`
- Monthly and per-category reports with `GROUP BY`
- Importing a bank's CSV export

## Project

**`spend add 12.50 food "lunch"`** and **`spend report --month 2026-12`**: the same Expense Tracker idea as the C# Guide, in Python, so you can compare the two languages side by side.

References: [JSON, CSV and SQLite](/python-reference/json-csv-sqlite), [classes and dataclasses](/python-reference/classes-and-dataclasses).
