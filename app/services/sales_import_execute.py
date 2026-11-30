"""Execute an authorized sales import.

The only write scope is a new customer for a source row classified NEW RECORD.
Existing customers are not updated, merged, or deleted. Parent links are not written.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.import_models import import_all_models
from app.models.enums import ActivityAction, EntityType
from app.models.models import Customer, User
from app.models.sales import CustomerSalesProfile, SalesAccountType, SalesRelationshipStatus
from app.models.sales_import import SalesImportBatch, SalesImportOutcome, SalesImportRun
from app.services.activity_service import OUTCOME_FAILURE, OUTCOME_SUCCESS, log_activity
from app.services.sales_import_prep import ACCOUNT_ID_PATTERN, MAPPING_VERSION, gate_decision

SCOPE = "new-records-only"
EXECUTABLE = {"AUTHORIZED", "FAILED", "ROLLED BACK"}


def ensure_sales_import_execution_tables(bind) -> None:
    import_all_models()
    Base.metadata.create_all(
        bind=bind,
        tables=[SalesImportRun.__table__, SalesImportOutcome.__table__],
    )


def authorize_import(
    db: Session,
    batch: SalesImportBatch,
    actor: User,
    *,
    scope: str,
    expected_inserts: int,
    statement: str,
) -> SalesImportRun:
    ensure_sales_import_execution_tables(db.get_bind())
    if batch.import_executed:
        raise ValueError("This batch has already been imported.")
    if scope != SCOPE:
        raise ValueError("The only import scope is new records only.")
    text = statement.strip()
    if len(text) < 20 or "new records only" not in text.casefold():
        raise ValueError("The authorization must state that the scope is new records only.")
    report = json.loads(batch.report_json)
    gate = gate_decision(report)
    if gate["decision"] == "BLOCKED":
        raise ValueError("The import is blocked. " + " ".join(gate["blockers"]))
    if expected_inserts != gate["eligible_inserts"]:
        raise ValueError(
            f"The expected insert count is {expected_inserts}. The report has {gate['eligible_inserts']} new records."
        )
    if batch.mapping_version != MAPPING_VERSION:
        raise ValueError("The mapping version is not the approved sales import mapping.")
    active = db.scalar(select(SalesImportRun).where(SalesImportRun.status == "IN PROGRESS"))
    if active is not None:
        raise ValueError("Another sales import is already in progress.")
    run = db.scalar(select(SalesImportRun).where(SalesImportRun.batch_id == batch.id))
    stamp = _now()
    payload = {
        "status": "AUTHORIZED",
        "reconciliation_status": None,
        "scope": SCOPE,
        "authorized_by_id": actor.id,
        "source_sha256": batch.source_sha256,
        "mapping_version": batch.mapping_version,
        "report_sha256": _report_hash(batch.report_json),
        "statement": text,
        "expected_inserts": gate["eligible_inserts"],
        "expected_reviews": gate["review"],
        "expected_rejections": gate["rejected"],
        "expected_skips": gate["existing_skipped"],
        "inserted_count": 0,
        "skipped_count": 0,
        "updated_count": 0,
        "review_count": 0,
        "rejected_count": 0,
        "failed_count": 0,
        "error_detail": None,
        "rollback_result": None,
        "reconciliation_json": None,
        "started_at": None,
        "completed_at": None,
    }
    if run is None:
        run = SalesImportRun(batch_id=batch.id, **payload)
        db.add(run)
    else:
        if run.status == "IN PROGRESS":
            raise ValueError("This import is already in progress.")
        for key, value in payload.items():
            setattr(run, key, value)
    db.flush()
    log_activity(
        db,
        user=actor,
        entity_type=EntityType.import_batch,
        entity_id=batch.id,
        action=ActivityAction.settings_updated,
        old_value=None,
        new_value={
            "action": "sales_import_authorized",
            "batch_id": str(batch.id),
            "source_sha256": batch.source_sha256,
            "mapping_version": batch.mapping_version,
            "scope": SCOPE,
            "expected_inserts": gate["eligible_inserts"],
            "expected_reviews": gate["review"],
            "expected_rejections": gate["rejected"],
            "statement": text,
            "authorized_at": stamp,
        },
        outcome=OUTCOME_SUCCESS,
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(run)
    return run


def execute_import(db: Session, batch: SalesImportBatch, actor: User) -> dict:
    ensure_sales_import_execution_tables(db.get_bind())
    if batch.import_executed:
        raise ValueError("This batch has already been imported.")
    run = db.scalar(select(SalesImportRun).where(SalesImportRun.batch_id == batch.id))
    if run is None or run.status not in EXECUTABLE:
        raise ValueError("The import has not been authorized.")
    if run.authorized_by_id != actor.id:
        raise ValueError("Only the user who authorized this batch can execute it.")
    if run.scope != SCOPE or run.source_sha256 != batch.source_sha256:
        raise ValueError("The authorization does not match this batch.")
    if run.report_sha256 != _report_hash(batch.report_json):
        raise ValueError("The reconciliation report changed after authorization.")
    report = json.loads(batch.report_json)
    gate = gate_decision(report)
    if gate["decision"] == "BLOCKED":
        raise ValueError("The import is blocked. " + " ".join(gate["blockers"]))
    if gate["eligible_inserts"] != run.expected_inserts:
        raise ValueError("The new-record count changed after authorization.")
    active = db.scalar(
        select(SalesImportRun).where(
            SalesImportRun.status == "IN PROGRESS",
            SalesImportRun.id != run.id,
        )
    )
    if active is not None:
        raise ValueError("Another sales import is already in progress.")
    before_count = _customer_count(db)
    originals = _snapshot(db)
    run_id = run.id
    try:
        with db.begin_nested():
            run.status = "IN PROGRESS"
            run.started_at = _now()
            db.flush()
            counts = _apply(db, batch, run, actor, report["records"])
            _verify_unchanged(db, originals)
            reconciliation = _reconcile(db, report["records"], counts, before_count)
            if not reconciliation["passed"]:
                raise RuntimeError(reconciliation["failure"])
            run.inserted_count = counts["INSERTED"]
            run.skipped_count = counts["EXISTING MATCH — SKIPPED"]
            run.updated_count = 0
            run.review_count = counts["REVIEW REQUIRED"]
            run.rejected_count = counts["REJECTED"]
            run.failed_count = counts["FAILED"]
            run.completed_at = _now()
            run.error_detail = None
            run.rollback_result = None
            run.reconciliation_json = json.dumps(reconciliation)
            held = counts["REVIEW REQUIRED"] or counts["REJECTED"] or counts["FAILED"]
            run.status = "COMPLETED WITH WARNINGS" if held else "COMPLETED"
            run.reconciliation_status = "RECONCILED WITH WARNINGS" if held else "RECONCILED"
            batch.import_executed = True
            batch.notes = "Initial import executed for new records only. Existing customers were not changed."
            log_activity(
                db,
                user=actor,
                entity_type=EntityType.import_batch,
                entity_id=batch.id,
                action=ActivityAction.import_completed,
                old_value={"customer_count": before_count},
                new_value={
                    "action": "sales_import_executed",
                    "batch_id": str(batch.id),
                    "status": run.status,
                    "reconciliation_status": run.reconciliation_status,
                    "inserted": run.inserted_count,
                    "skipped": run.skipped_count,
                    "updated": 0,
                    "review": run.review_count,
                    "rejected": run.rejected_count,
                    "failed": run.failed_count,
                },
                outcome=OUTCOME_SUCCESS,
                module="sales",
                commit=False,
            )
    except Exception as exc:
        db.expire_all()
        run = db.get(SalesImportRun, run_id)
        batch = db.get(SalesImportBatch, batch.id)
        after_count = _customer_count(db)
        verified = after_count == before_count
        run.status = "ROLLED BACK" if verified else "FAILED"
        run.reconciliation_status = "RECONCILIATION FAILED"
        run.error_detail = str(exc)[:2000]
        run.completed_at = _now()
        run.rollback_result = (
            "The uncommitted import was rolled back. The customer count is unchanged."
            if verified
            else "The customer count changed. Rollback was not verified."
        )
        batch.import_executed = False
        log_activity(
            db,
            user=actor,
            entity_type=EntityType.import_batch,
            entity_id=batch.id,
            action=ActivityAction.import_completed,
            old_value={"customer_count": before_count},
            new_value={"action": "sales_import_failed", "error": run.error_detail, "rollback_result": run.rollback_result},
            outcome=OUTCOME_FAILURE,
            module="sales",
            commit=False,
        )
        db.commit()
        raise RuntimeError(run.error_detail) from exc
    db.commit()
    db.refresh(run)
    return execution_view(db, batch, run)


def execution_view(db: Session, batch: SalesImportBatch, run: SalesImportRun | None) -> dict:
    outcomes = []
    if run is not None:
        outcomes = list(
            db.scalars(
                select(SalesImportOutcome)
                .where(SalesImportOutcome.run_id == run.id)
                .order_by(SalesImportOutcome.source_row)
            ).all()
        )
    return {
        "batch_id": batch.id,
        "run_id": None if run is None else run.id,
        "source_filename": batch.source_filename,
        "source_sha256": batch.source_sha256,
        "source_version": batch.source_version,
        "mapping_version": batch.mapping_version,
        "import_executed": batch.import_executed,
        "status": "PENDING AUTHORIZATION" if run is None else run.status,
        "reconciliation_status": None if run is None else run.reconciliation_status,
        "scope": None if run is None else run.scope,
        "authorized_by_id": None if run is None else run.authorized_by_id,
        "statement": None if run is None else run.statement,
        "expected_inserts": None if run is None else run.expected_inserts,
        "inserted": 0 if run is None else run.inserted_count,
        "skipped": 0 if run is None else run.skipped_count,
        "updated": 0 if run is None else run.updated_count,
        "review": 0 if run is None else run.review_count,
        "rejected": 0 if run is None else run.rejected_count,
        "failed": 0 if run is None else run.failed_count,
        "error_detail": None if run is None else run.error_detail,
        "rollback_result": None if run is None else run.rollback_result,
        "started_at": None if run is None else run.started_at,
        "completed_at": None if run is None else run.completed_at,
        "reconciliation": None if run is None or not run.reconciliation_json else json.loads(run.reconciliation_json),
        "outcomes_truncated": len(outcomes) > 100,
        "outcomes": [_outcome(row) for row in outcomes[:100]],
        "live_write": bool(batch.import_executed),
    }


def _apply(db: Session, batch: SalesImportBatch, run: SalesImportRun, actor: User, records: list[dict]) -> dict[str, int]:
    db.query(SalesImportOutcome).filter(SalesImportOutcome.run_id == run.id).delete(synchronize_session=False)
    types = {row.name.casefold(): row.id for row in db.scalars(select(SalesAccountType)).all() if row.name}
    statuses = {row.name.casefold(): row.id for row in db.scalars(select(SalesRelationshipStatus)).all() if row.name}
    owners: dict[str, list[UUID]] = {}
    for user in db.scalars(select(User)).all():
        label = f"{user.first_name or ''} {user.last_name or ''}".strip().casefold()
        if label:
            owners.setdefault(label, []).append(user.id)
    counts = {
        "INSERTED": 0,
        "EXISTING MATCH — SKIPPED": 0,
        "REVIEW REQUIRED": 0,
        "REJECTED": 0,
        "FAILED": 0,
        "new_confirmed": 0,
    }
    for row in records:
        outcome, detail, customer_id = _one(db, actor, row, types, statuses, owners)
        counts[outcome] += 1
        if row["classification"] == "NEW RECORD" and outcome in {"INSERTED", "EXISTING MATCH — SKIPPED"}:
            counts["new_confirmed"] += 1
        db.add(
            SalesImportOutcome(
                run_id=run.id,
                batch_id=batch.id,
                source_row=int(row["row_number"]),
                account_id=(row.get("account_id") or "")[:20],
                company_name=(row.get("company_name") or "")[:200],
                outcome=outcome,
                detail=detail,
                customer_id=customer_id,
            )
        )
    db.flush()
    return counts


def _one(db, actor, row, types, statuses, owners) -> tuple[str, str, UUID | None]:
    classification = row["classification"]
    if classification == "INVALID RECORD":
        return "REJECTED", " ".join(row["errors"]), None
    if classification == "EXISTING RECORD":
        if any(item.get("recommended_action") == "REVIEW" for item in row["collisions"]):
            return "REVIEW REQUIRED", "The existing Account ID has a different company name. It was not changed.", None
        return "EXISTING MATCH — SKIPPED", "The Account ID and company name already match. No field was overwritten.", None
    if classification != "NEW RECORD":
        return "REVIEW REQUIRED", "The row has a warning or a possible duplicate. It was not imported.", None
    account_id = row.get("account_id") or ""
    name = row.get("company_name") or ""
    if not ACCOUNT_ID_PATTERN.fullmatch(account_id) or not name or len(name) > 200:
        return "REJECTED", "The new-record row failed an identity check at execution and was not inserted.", None
    current = db.scalar(select(Customer).where(Customer.code == account_id))
    if current is not None:
        if _same_customer(current, row):
            return "EXISTING MATCH — SKIPPED", "This Account ID was already imported with the same mapped fields.", current.id
        return "REVIEW REQUIRED", "This Account ID already exists with different mapped fields. It was not overwritten.", None
    customer = _insert_new_account(db, actor, row, types, statuses, owners)
    detail = "Inserted with the source Account ID."
    if row.get("parent_account_id"):
        detail += " The parent reference was not imported because customers have no parent column."
    return "INSERTED", detail, customer.id


def _insert_new_account(db, actor, row, types, statuses, owners) -> Customer:
    website = (row.get("website") or "").strip()
    country = (row.get("country") or "").strip()
    state = (row.get("state") or "").strip()
    city = (row.get("city") or "").strip()
    currency = (row.get("currency") or "").strip()
    customer = Customer(
        name=row["company_name"].strip(),
        code=row["account_id"],
        website=website or None,
        country=country or None,
        state=state or None,
        city=city or None,
        is_active=True,
    )
    if re.fullmatch(r"[A-Za-z]{3}", currency):
        customer.default_currency_code = currency.upper()
    db.add(customer)
    db.flush()
    type_id = types.get((row.get("account_type") or "").casefold())
    status_id = statuses.get((row.get("relationship_status") or "").casefold())
    owner_matches = owners.get((row.get("owner") or "").strip().casefold(), [])
    owner_id = owner_matches[0] if len(owner_matches) == 1 else None
    notes = (row.get("notes") or "").strip()
    if type_id or status_id or owner_id or notes:
        db.add(
            CustomerSalesProfile(
                customer_id=customer.id,
                account_type_id=type_id,
                relationship_status_id=status_id,
                owner_user_id=owner_id,
                notes=notes or None,
                created_by_id=actor.id,
                updated_by_id=actor.id,
            )
        )
        db.flush()
    return customer


def _reconcile(db, records: list[dict], counts: dict[str, int], before_count: int) -> dict:
    new_rows = [row for row in records if row["classification"] == "NEW RECORD"]
    codes = [row["account_id"] for row in new_rows]
    found = {
        row.code: row
        for row in db.scalars(select(Customer).where(Customer.code.in_(codes))).all()
    } if codes else {}
    missing = [code for code in codes if code not in found]
    mismatched = []
    for row in new_rows:
        customer = found.get(row["account_id"])
        if customer is not None and not _same_customer(customer, row):
            mismatched.append(row["account_id"])
    duplicate_codes = [code for code, count in Counter_codes(codes).items() if count > 1]
    after_count = _customer_count(db)
    inserted = counts["INSERTED"]
    skipped = counts["EXISTING MATCH — SKIPPED"]
    failure = ""
    if missing:
        failure = "Imported Account IDs are missing after the write."
    elif mismatched:
        failure = "An imported Account ID does not match the source fields."
    elif duplicate_codes:
        failure = "The source new-record set contains a duplicate Account ID."
    elif after_count != before_count + inserted:
        failure = "The customer count does not match the inserted rows."
    elif counts["new_confirmed"] != len(new_rows):
        failure = "A new record was neither inserted nor confirmed as an existing match."
    elif counts["FAILED"]:
        failure = "A source row failed during execution."
    return {
        "passed": failure == "",
        "failure": failure,
        "source_records": len(records),
        "eligible_inserts": len(new_rows),
        "inserted": inserted,
        "existing_skipped": skipped,
        "updated": 0,
        "rejected": counts["REJECTED"],
        "review": counts["REVIEW REQUIRED"],
        "failed": counts["FAILED"],
        "missing_ids": missing,
        "mismatched_ids": mismatched,
        "duplicate_ids": duplicate_codes,
        "customer_count_before": before_count,
        "customer_count_after": after_count,
        "parents_imported": False,
    }


def _same_customer(customer: Customer, row: dict) -> bool:
    if customer.code != row.get("account_id") or customer.name != (row.get("company_name") or "").strip():
        return False
    if (customer.website or "") != (row.get("website") or "").strip():
        return False
    if (customer.country or "") != (row.get("country") or "").strip():
        return False
    if (customer.state or "") != (row.get("state") or "").strip():
        return False
    if (customer.city or "") != (row.get("city") or "").strip():
        return False
    currency = (row.get("currency") or "").strip()
    if re.fullmatch(r"[A-Za-z]{3}", currency) and customer.default_currency_code != currency.upper():
        return False
    return True


def _verify_unchanged(db: Session, originals: dict) -> None:
    if not originals:
        return
    rows = db.scalars(select(Customer).where(Customer.id.in_(list(originals)))).all()
    if len(rows) != len(originals):
        raise RuntimeError("An existing customer disappeared during the import.")
    for customer in rows:
        if _fingerprint(customer) != originals[customer.id]:
            raise RuntimeError(f"Existing customer {customer.code or customer.id} was changed. The import was stopped.")


def _snapshot(db: Session) -> dict:
    return {row.id: _fingerprint(row) for row in db.scalars(select(Customer)).all()}


def _fingerprint(customer: Customer) -> tuple:
    return (
        customer.code,
        customer.name,
        customer.website,
        customer.country,
        customer.state,
        customer.city,
        customer.default_currency_code,
        customer.is_active,
        customer.notes,
    )


def _customer_count(db: Session) -> int:
    return int(db.scalar(select(func.count()).select_from(Customer)) or 0)


def _report_hash(report_json: str) -> str:
    return hashlib.sha256(report_json.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _outcome(row: SalesImportOutcome) -> dict:
    return {
        "source_row": row.source_row,
        "account_id": row.account_id,
        "company_name": row.company_name,
        "outcome": row.outcome,
        "detail": row.detail,
        "customer_id": row.customer_id,
    }


def Counter_codes(codes: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for code in codes:
        counts[code] = counts.get(code, 0) + 1
    return counts
