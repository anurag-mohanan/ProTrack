"""Phase 20 saved views and bulk-operation history. Does not change customers."""

from __future__ import annotations

from sqlalchemy.engine import Engine

from app.db.base import Base
from app.db.import_models import import_all_models


def ensure_phase117_sales_queue_foundation(engine: Engine) -> None:
    import_all_models()
    from app.models.sales import SalesBulkOperation, SalesBulkOperationItem, SalesSavedView

    Base.metadata.create_all(
        bind=engine,
        tables=[
            SalesSavedView.__table__,
            SalesBulkOperation.__table__,
            SalesBulkOperationItem.__table__,
        ],
    )
