"""Open Phase 16 exception rows. Does not import customers."""

from __future__ import annotations

import os
from pathlib import Path

DB = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
os.environ["DATABASE_URL"] = "sqlite:///" + DB.resolve().as_posix()

from sqlalchemy import func, select

from app.core.permissions import is_admin
from app.db.session import SessionLocal, engine
from app.db.tenant_filter import use_tenant
from app.models.commercial import PROSOHM_TENANT_ID
from app.models.models import Customer, User
from app.models.sales_import import SalesImportBatch, SalesImportException, SalesLookupMapping
from app.services.sales_exception import open_batch_review, summary


def main() -> None:
    if engine.dialect.name != "sqlite" or "protrack.db" not in str(engine.url):
        raise SystemExit(f"Refusing database {engine.url}.")
    db = SessionLocal()
    try:
        with use_tenant(PROSOHM_TENANT_ID):
            before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
            admin = next(user for user in db.scalars(select(User)).all() if is_admin(db, user))
            batch = db.scalar(
                select(SalesImportBatch).where(
                    SalesImportBatch.source_sha256 == "3d2ccecdc16ec801dc162ae259dcad814a0bcf776b6e3f9fb53548cb15dd388b",
                    SalesImportBatch.import_executed.is_(True),
                )
            )
            if batch is None:
                raise SystemExit("The executed Phase 16 batch was not found.")
            result = open_batch_review(db, batch, admin)
            after = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
            if after != before:
                raise SystemExit(f"Customer count changed from {before} to {after}.")
            parents = int(
                db.scalar(select(func.count()).select_from(Customer).where(Customer.parent_customer_id.is_not(None))) or 0
            )
            board = summary(db, batch.id)
            mappings = int(
                db.scalar(select(func.count()).select_from(SalesLookupMapping).where(SalesLookupMapping.batch_id == batch.id)) or 0
            )
            exceptions = int(
                db.scalar(select(func.count()).select_from(SalesImportException).where(SalesImportException.batch_id == batch.id)) or 0
            )
            print("customers", after, "created_exceptions", result["created"], "exceptions", exceptions)
            print("mappings", mappings, "parents_set", parents)
            print("summary", board["total"], board["by_category"], board["outstanding"])
    finally:
        db.close()


if __name__ == "__main__":
    main()
