"""Customer directory fields. Does not change quotes, invoices, or projects."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine


_COLUMNS = {
    "customers": {
        "linkedin_url": "VARCHAR(500)",
        "industry": "VARCHAR(120)",
        "customer_since": "DATE",
    },
    "contacts": {
        "linkedin_url": "VARCHAR(500)",
    },
}


def ensure_phase122_customer_directory(engine: Engine) -> None:
    dialect = engine.dialect.name
    with engine.begin() as connection:
        for table, columns in _COLUMNS.items():
            if dialect == "sqlite":
                tables = {row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
                if table not in tables:
                    continue
                present = {row[1] for row in connection.execute(text(f"PRAGMA table_info({table})")).fetchall()}
                for name, column_type in columns.items():
                    if name not in present:
                        connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {column_type}"))
            else:
                for name, column_type in columns.items():
                    connection.execute(text(
                        f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {name} {column_type}"
                    ))
