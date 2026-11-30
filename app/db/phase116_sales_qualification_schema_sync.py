"""Phase 19 sales qualification columns, notes, and activities.

Does not update customers, Account IDs, import batches, or source-preservation rows.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.import_models import import_all_models

_PROFILE_COLUMNS = (
    ("qualification_status_id", "CHAR(36)", "UUID"),
    ("research_status_id", "CHAR(36)", "UUID"),
    ("target_market", "VARCHAR(200)", "VARCHAR(200)"),
    ("capabilities", "TEXT", "TEXT"),
    ("areas_of_interest", "TEXT", "TEXT"),
    ("competitor_notes", "TEXT", "TEXT"),
    ("last_researched_on", "DATE", "DATE"),
    ("next_review_on", "DATE", "DATE"),
)


def ensure_phase116_sales_qualification_foundation(engine: Engine) -> None:
    import_all_models()
    from app.models.sales import (
        SalesAccountActivity,
        SalesAccountNote,
        SalesQualificationStatus,
        SalesResearchStatus,
    )

    dialect = engine.dialect.name
    with engine.begin() as connection:
        if dialect == "sqlite":
            present = {
                row[1]
                for row in connection.execute(text("PRAGMA table_info(customer_sales_profiles)")).fetchall()
            }
            for name, sqlite_type, _pg_type in _PROFILE_COLUMNS:
                if name not in present:
                    connection.execute(
                        text(f"ALTER TABLE customer_sales_profiles ADD COLUMN {name} {sqlite_type}")
                    )
        else:
            for name, _sqlite_type, pg_type in _PROFILE_COLUMNS:
                connection.execute(
                    text(
                        f"ALTER TABLE customer_sales_profiles ADD COLUMN IF NOT EXISTS {name} {pg_type}"
                    )
                )
    Base.metadata.create_all(
        bind=engine,
        tables=[
            SalesQualificationStatus.__table__,
            SalesResearchStatus.__table__,
            SalesAccountNote.__table__,
            SalesAccountActivity.__table__,
        ],
    )

    from app.services.sales_profile_service import ensure_sales_lookups

    with Session(engine) as session:
        ensure_sales_lookups(session)
        session.commit()
