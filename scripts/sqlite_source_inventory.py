"""Read-only source inventory. Prints structure and counts, not cell values."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

PRIORITY = (
    "customers",
    "contacts",
    "projects",
    "milestones",
    "timesheets",
    "timesheet_entries",
    "quotes",
    "quote_invoice_lines",
    "quote_payment_lines",
    "quote_payment_milestones",
    "expenses",
    "tickets",
    "ticket_comments",
    "document_assets",
    "users",
)


def main() -> None:
    path = Path(sys.argv[1]).resolve()
    if path.name == "protrack.db" and "rehearsal" not in str(path).lower():
        raise SystemExit("Refusing the live database. Pass a snapshot path.")
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    names = [
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"
        )
    ]
    print("TABLES", len(names))
    total = 0
    for name in names:
        count = connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        total += count
        if name in PRIORITY or count:
            columns = [row[1] for row in connection.execute(f'PRAGMA table_info("{name}")')]
            tenant = "tenant" if "tenant_id" in columns else "global"
            print(f"ROW {name} {count} {tenant}")
    print("ROWS", total)
    connection.close()


if __name__ == "__main__":
    main()
