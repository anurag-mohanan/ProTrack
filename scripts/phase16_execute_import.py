"""Execute the authorized new-record sales import against the local ProTrack database.

Refuses any other database. Takes a read-only backup first. Does not update,
merge, or delete existing customers.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
from pathlib import Path

DB = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
SOURCE = Path(r"C:\Users\anumoh\Downloads\Prosohm_Global_Sales_Database_v62_Repaired.xlsx")
BACKUP = Path(os.environ["LOCALAPPDATA"]) / "protrack-pg" / "rehearsal" / "protrack-phase16-pre-import.db"
EXPECTED_HASH = "3d2ccecdc16ec801dc162ae259dcad814a0bcf776b6e3f9fb53548cb15dd388b"
STATEMENT = "Authorize new records only. Existing customers stay unchanged. Phase 16 initial import."


def _uri(path: Path) -> str:
    return "file:" + path.resolve().as_posix() + "?mode=ro"


def _count(path: Path) -> int:
    connection = sqlite3.connect(_uri(path), uri=True)
    try:
        return connection.execute("select count(*) from customers").fetchone()[0]
    finally:
        connection.close()


def backup() -> None:
    BACKUP.parent.mkdir(parents=True, exist_ok=True)
    if not BACKUP.exists():
        source = sqlite3.connect(_uri(DB), uri=True)
        target = sqlite3.connect(BACKUP)
        try:
            source.backup(target)
        finally:
            source.close()
            target.close()
    check = sqlite3.connect(_uri(BACKUP), uri=True)
    try:
        integrity = check.execute("pragma integrity_check").fetchone()[0]
    finally:
        check.close()
    if integrity != "ok":
        raise SystemExit(f"Backup integrity check returned {integrity}.")
    if _count(BACKUP) != _count(DB):
        raise SystemExit("Backup customer count does not match the source database.")
    print("backup", BACKUP)
    print("backup_customers", _count(BACKUP))


def main() -> None:
    content = SOURCE.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    if digest != EXPECTED_HASH:
        raise SystemExit("The workbook hash does not match the Phase 15 repaired file.")
    backup()
    os.environ["DATABASE_URL"] = "sqlite:///" + DB.resolve().as_posix()
    from sqlalchemy import func, select

    from app.core.permissions import is_admin
    from app.db.session import SessionLocal, engine
    from app.db.tenant_filter import use_tenant
    from app.models.commercial import PROSOHM_TENANT_ID
    from app.models.models import Customer, User
    from app.models.sales import SalesAccountType, SalesRelationshipStatus
    from app.models.sales_import import SalesImportBatch
    from app.services.sales_import_execute import authorize_import, execute_import
    from app.services.sales_import_prep import prepare_workbook

    if "protrack.db" not in str(engine.url) or engine.dialect.name != "sqlite":
        raise SystemExit(f"Refusing database {engine.url}.")
    db = SessionLocal()
    try:
        with use_tenant(PROSOHM_TENANT_ID):
            originals = {
                row.id: (row.code, row.name, row.website, row.country, row.state, row.city, row.is_active)
                for row in db.scalars(select(Customer)).all()
            }
            admin = next(user for user in db.scalars(select(User)).all() if is_admin(db, user))
            accounts = [
                {"code": row.code or "", "name": row.name or "", "website": row.website or ""}
                for row in db.scalars(select(Customer)).all()
            ]
            report = prepare_workbook(
                content,
                SOURCE.name,
                worksheet=None,
                existing_accounts=accounts,
                account_types={row.name.casefold() for row in db.scalars(select(SalesAccountType)).all() if row.name},
                relationship_statuses={
                    row.name.casefold() for row in db.scalars(select(SalesRelationshipStatus)).all() if row.name
                },
                owner_names=[
                    f"{row.first_name or ''} {row.last_name or ''}".strip()
                    for row in db.scalars(select(User)).all()
                ],
            )
            gate = report["gate"]
            print("gate", gate["decision"], "inserts", gate["eligible_inserts"], "review", gate["review"], "rejected", gate["rejected"])
            print("blockers", gate["blockers"])
            if gate["decision"] == "BLOCKED":
                raise SystemExit("Import blocked.")
            existing = db.scalar(
                select(SalesImportBatch).where(
                    SalesImportBatch.source_sha256 == digest,
                    SalesImportBatch.import_executed.is_(True),
                )
            )
            if existing is not None:
                print("already_imported", existing.id)
                return
            batch = SalesImportBatch(
                source_filename=SOURCE.name,
                source_sha256=digest,
                source_version=report["source"]["version"],
                worksheet_name=report["source"]["worksheet"],
                prepared_by_id=admin.id,
                mapping_version=report["mapping_version"],
                validation_status="ERRORS" if report["summary"]["invalid_records"] else "WARNINGS",
                dry_run_status="DRY_RUN_COMPLETE",
                import_executed=False,
                source_rows=report["summary"]["source_records"],
                valid_rows=report["summary"]["valid_records"],
                error_count=report["summary"]["invalid_records"],
                warning_count=report["summary"]["warnings"],
                review_status="REVIEW_REQUIRED",
                notes="Phase 16 authorization pending. No customer write has been made yet.",
                report_json=__import__("json").dumps(report),
            )
            db.add(batch)
            db.commit()
            db.refresh(batch)
            authorize_import(
                db,
                batch,
                admin,
                scope="new-records-only",
                expected_inserts=gate["eligible_inserts"],
                statement=STATEMENT,
            )
            result = execute_import(db, batch, admin)
            print("batch", result["batch_id"])
            print("status", result["status"])
            print("reconciliation", result["reconciliation_status"])
            print("inserted", result["inserted"], "skipped", result["skipped"], "updated", result["updated"])
            print("review", result["review"], "rejected", result["rejected"], "failed", result["failed"])
            for row in db.scalars(select(Customer).where(Customer.id.in_(list(originals)))).all():
                current = (row.code, row.name, row.website, row.country, row.state, row.city, row.is_active)
                if current != originals[row.id]:
                    raise SystemExit(f"Existing customer changed: {row.code}")
            sample = db.scalar(select(Customer).where(Customer.code == "ACC-000001"))
            print("sample", None if sample is None else (sample.code, sample.name))
            print("customers", db.scalar(select(func.count()).select_from(Customer)))
    finally:
        db.close()


if __name__ == "__main__":
    main()
