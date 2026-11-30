"""Import every missing valid Account ID from the latest sales workbook."""

from __future__ import annotations

import hashlib
import os
import sqlite3
from pathlib import Path

SOURCE = Path(r"C:\Users\anumoh\Downloads\Prosohm_Global_Sales_Database_v62_Repaired.xlsx")
DB = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
BACKUP = Path(os.environ["LOCALAPPDATA"]) / "protrack-pg" / "rehearsal" / "protrack-phase18-pre-full-import.db"


def backup() -> None:
    BACKUP.parent.mkdir(parents=True, exist_ok=True)
    if not BACKUP.exists():
        source = sqlite3.connect("file:" + DB.resolve().as_posix() + "?mode=ro", uri=True)
        target = sqlite3.connect(BACKUP)
        try:
            source.backup(target)
        finally:
            source.close()
            target.close()
    check = sqlite3.connect("file:" + BACKUP.resolve().as_posix() + "?mode=ro", uri=True)
    try:
        integrity = check.execute("pragma integrity_check").fetchone()[0]
        count = check.execute("select count(*) from customers").fetchone()[0]
    finally:
        check.close()
    if integrity != "ok":
        raise SystemExit(f"Backup integrity check returned {integrity}.")
    print("backup", BACKUP)
    print("backup_customers", count)


def main() -> None:
    content = SOURCE.read_bytes()
    print("source", SOURCE.name)
    print("bytes", len(content))
    print("sha256", hashlib.sha256(content).hexdigest())
    backup()
    os.environ["DATABASE_URL"] = "sqlite:///" + DB.resolve().as_posix()
    from sqlalchemy import func, select

    from app.core.permissions import is_admin
    from app.db.session import SessionLocal, engine
    from app.db.tenant_filter import use_tenant
    from app.models.commercial import PROSOHM_TENANT_ID
    from app.models.models import Customer, User
    from app.models.sales_import import SalesImportBatch
    from app.services.sales_full_import import execute_full_import, plan_full_import

    if engine.dialect.name != "sqlite" or "protrack.db" not in str(engine.url):
        raise SystemExit(f"Refusing database {engine.url}.")
    db = SessionLocal()
    try:
        with use_tenant(PROSOHM_TENANT_ID):
            digest = hashlib.sha256(content).hexdigest()
            done = db.scalar(
                select(SalesImportBatch).where(
                    SalesImportBatch.source_sha256 == digest,
                    SalesImportBatch.dry_run_status == "FULL_UNIVERSE_EXECUTED",
                )
            )
            if done is not None:
                print("already_executed", done.id)
                return
            admin = next(user for user in db.scalars(select(User)).all() if is_admin(db, user))
            plan = plan_full_import(content, SOURCE.name, db)
            before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
            print("customers_before", before)
            print("source_records", plan["source_records"])
            print("unique_ids", plan["unique_account_ids"])
            print("already", plan["already_in_database"])
            print("missing", plan["missing_from_database"])
            print("inserts", plan["expected_inserts"])
            print("collisions", plan["id_collisions"])
            print("failed", plan["failed"])
            print("duplicate_warnings", plan["duplicate_warnings"])
            print("unresolved_lookups", plan["unresolved_lookups"])
            print("unresolved_parents", plan["unresolved_parents"])
            print("live_not_in_source", len(plan["live_accounts_not_in_source"]))
            result = execute_full_import(db, content, SOURCE.name, admin)
            print("batch", result["batch_id"])
            print("inserted", result["inserted"])
            print("skipped", result["existing_skipped"])
            print("collisions_after", result["id_collisions"])
            print("failed_after", result["failed"])
            print("customers_after", result["customer_count_after"])
            print("status", result["status"], result["reconciliation_status"])
    finally:
        db.close()


if __name__ == "__main__":
    main()
