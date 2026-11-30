"""Phase 23 follow-up priority. Does not change customers or source rows."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.db.import_models import import_all_models


def ensure_phase120_sales_work_queue_foundation(engine: Engine) -> None:
    import_all_models()
    dialect = engine.dialect.name
    statements = {
        "sqlite": (
            ("sales_account_activities", "priority", "VARCHAR(20) DEFAULT 'normal'"),
            ("sales_account_activities", "completed_by_id", "CHAR(36)"),
            ("sales_saved_views", "surface", "VARCHAR(20) DEFAULT 'accounts'"),
        ),
        "postgresql": (
            ("sales_account_activities", "priority", "VARCHAR(20) DEFAULT 'normal'"),
            ("sales_account_activities", "completed_by_id", "UUID"),
            ("sales_saved_views", "surface", "VARCHAR(20) DEFAULT 'accounts'"),
        ),
    }
    with engine.begin() as connection:
        tables = set()
        if dialect == "sqlite":
            tables = {row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
        for table, column, declaration in statements.get(dialect, statements["postgresql"]):
            if dialect == "sqlite":
                if table not in tables:
                    continue
                present = {row[1] for row in connection.execute(text(f"PRAGMA table_info({table})")).fetchall()}
                if column not in present:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}"))
            else:
                connection.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {declaration}"))
