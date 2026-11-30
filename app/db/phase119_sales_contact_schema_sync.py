"""Phase 22 sales contacts. Does not change customers, Account IDs, or source rows."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.import_models import import_all_models


def ensure_phase119_sales_contact_foundation(engine: Engine) -> None:
    import_all_models()
    from app.models.sales import (
        SalesContact,
        SalesContactInfluence,
        SalesContactNote,
        SalesContactRelationship,
        SalesContactRole,
        SalesContactRoleLink,
    )

    dialect = engine.dialect.name
    with engine.begin() as connection:
        for table, column in (
            ("sales_account_activities", "contact_id"),
            ("sales_bulk_operation_items", "contact_id"),
        ):
            if dialect == "sqlite":
                present = {row[1] for row in connection.execute(text(f"PRAGMA table_info({table})")).fetchall()}
                if column not in present and table in {
                    row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()
                }:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} CHAR(36)"))
            else:
                connection.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} UUID"))
    Base.metadata.create_all(
        bind=engine,
        tables=[
            SalesContactRole.__table__,
            SalesContactInfluence.__table__,
            SalesContactRelationship.__table__,
            SalesContact.__table__,
            SalesContactRoleLink.__table__,
            SalesContactNote.__table__,
        ],
    )
    from app.services.sales_contact_service import ensure_contact_lookups

    with Session(engine) as session:
        ensure_contact_lookups(session)
        session.commit()
