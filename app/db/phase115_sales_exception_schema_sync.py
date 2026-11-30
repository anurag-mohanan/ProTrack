"""Phase 17 sales exception tables and an empty parent reference on customers."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.db.base import Base
from app.db.import_models import import_all_models


def ensure_phase115_sales_exception_foundation(engine: Engine) -> None:
    import_all_models()
    from app.models.sales_import import (
        SalesDataCorrection,
        SalesImportException,
        SalesImportExceptionAudit,
        SalesAccountSource,
        SalesLookupMapping,
    )

    Base.metadata.create_all(
        bind=engine,
        tables=[
            SalesImportException.__table__,
            SalesImportExceptionAudit.__table__,
            SalesLookupMapping.__table__,
            SalesDataCorrection.__table__,
            SalesAccountSource.__table__,
        ],
    )
    dialect = engine.dialect.name
    with engine.begin() as connection:
        if dialect == "sqlite":
            rows = connection.execute(text("PRAGMA table_info(customers)")).fetchall()
            names = {row[1] for row in rows}
            if "parent_customer_id" not in names:
                connection.execute(text("ALTER TABLE customers ADD COLUMN parent_customer_id CHAR(36)"))
        else:
            connection.execute(text("ALTER TABLE customers ADD COLUMN IF NOT EXISTS parent_customer_id UUID"))
