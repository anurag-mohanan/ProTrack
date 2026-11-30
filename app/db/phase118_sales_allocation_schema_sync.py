"""Phase 21 allocation targets and allocation fields on bulk history.

Does not change customers, Account IDs, import batches, or source-preservation rows.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.db.base import Base
from app.db.import_models import import_all_models

_OPERATION_COLUMNS = (
    ("batch_name", "VARCHAR(120)", "VARCHAR(120)"),
    ("allocation_method", "VARCHAR(40)", "VARCHAR(40)"),
)


def ensure_phase118_sales_allocation_foundation(engine: Engine) -> None:
    import_all_models()
    from app.models.sales import SalesOwnerAllocationTarget

    dialect = engine.dialect.name
    with engine.begin() as connection:
        if dialect == "sqlite":
            present = {row[1] for row in connection.execute(text("PRAGMA table_info(sales_bulk_operations)")).fetchall()}
            for name, sqlite_type, _pg_type in _OPERATION_COLUMNS:
                if name not in present:
                    connection.execute(text(f"ALTER TABLE sales_bulk_operations ADD COLUMN {name} {sqlite_type}"))
        else:
            for name, _sqlite_type, pg_type in _OPERATION_COLUMNS:
                connection.execute(text(f"ALTER TABLE sales_bulk_operations ADD COLUMN IF NOT EXISTS {name} {pg_type}"))
    Base.metadata.create_all(bind=engine, tables=[SalesOwnerAllocationTarget.__table__])
