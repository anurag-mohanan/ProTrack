"""Import every missing valid Account ID. Existing customers are not changed."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.phase115_sales_exception_schema_sync import ensure_phase115_sales_exception_foundation
from app.models.enums import ActivityAction, EntityType
from app.models.models import Customer, User
from app.models.sales import CustomerSalesProfile, SalesAccountType, SalesRelationshipStatus
from app.models.sales_import import (
    SalesAccountSource,
    SalesImportBatch,
    SalesImportOutcome,
    SalesImportRun,
)
from app.services.activity_service import OUTCOME_FAILURE, OUTCOME_SUCCESS, log_activity
from app.services.sales_import_prep import (
    ACCOUNT_ID_PATTERN,
    MAPPING_VERSION,
    _normalize_name,
    prepare_workbook,
)

POLICY = "full-valid-account-universe"


def plan_full_import(content: bytes, filename: str, db: Session) -> dict:
    accounts = [
        {"code": row.code or "", "name": row.name or "", "website": row.website or ""}
        for row in db.scalars(select(Customer)).all()
    ]
    report = prepare_workbook(
        content,
        filename,
        worksheet=None,
        existing_accounts=accounts,
        account_types={row.name.casefold() for row in db.scalars(select(SalesAccountType)).all() if row.name},
        relationship_statuses={row.name.casefold() for row in db.scalars(select(SalesRelationshipStatus)).all() if row.name},
        owner_names=[f"{row.first_name or ''} {row.last_name or ''}".strip() for row in db.scalars(select(User)).all()],
    )
    return build_plan(report, accounts)


def build_plan(report: dict, existing_accounts: list[dict]) -> dict:
    existing = {row["code"]: row for row in existing_accounts if row.get("code")}
    duplicate_ids = set(report["id_integrity"]["duplicate_ids"])
    source_ids = set()
    rows = []
    for record in report["records"]:
        decision = _decision(record, duplicate_ids, existing)
        source_ids.add(record["account_id"])
        rows.append({**decision, "record": record})
    counts = Counter(row["outcome"] for row in rows)
    live_only = sorted(code for code in existing if code not in source_ids)
    return {
        "policy": POLICY,
        "live_write": False,
        "source": report["source"],
        "mapping_version": MAPPING_VERSION,
        "source_records": report["summary"]["source_records"],
        "unique_account_ids": report["id_integrity"]["unique_ids"],
        "duplicate_source_ids": sorted(duplicate_ids),
        "invalid_account_ids": report["id_integrity"]["invalid_ids"],
        "missing_account_ids": report["id_integrity"]["missing_ids"],
        "already_in_database": counts["EXISTING ACCOUNT — SKIPPED"] + counts["ACCOUNT ID COLLISION"],
        "missing_from_database": counts["INSERTED"],
        "expected_inserts": counts["INSERTED"],
        "existing_skipped": counts["EXISTING ACCOUNT — SKIPPED"],
        "id_collisions": counts["ACCOUNT ID COLLISION"],
        "failed": counts["FAILED"],
        "duplicate_warnings": sum(1 for row in rows if row["duplicate_warnings"]),
        "unresolved_lookups": sum(1 for row in rows if row["unresolved_lookups"]),
        "unresolved_parents": sum(1 for row in rows if row["unresolved_parent"]),
        "live_accounts_not_in_source": live_only,
        "projected_customer_count": None,
        "rows": rows,
        "report": report,
    }


def execute_full_import(db: Session, content: bytes, filename: str, actor: User) -> dict:
    ensure_phase115_sales_exception_foundation(db.get_bind())
    plan = plan_full_import(content, filename, db)
    before = _count(db)
    originals = {row.id: (row.code, row.name, row.website, row.country, row.state, row.city, row.is_active, row.notes) for row in db.scalars(select(Customer)).all()}
    plan["projected_customer_count"] = before + plan["expected_inserts"]
    batch = SalesImportBatch(
        source_filename=filename,
        source_sha256=plan["source"]["sha256"],
        source_version=plan["source"]["version"],
        worksheet_name=plan["source"]["worksheet"],
        prepared_by_id=actor.id,
        mapping_version=MAPPING_VERSION,
        validation_status="VALID" if plan["failed"] == 0 and plan["id_collisions"] == 0 else "REVIEW",
        dry_run_status="FULL_UNIVERSE_PREVIEW",
        import_executed=False,
        source_rows=plan["source_records"],
        valid_rows=plan["expected_inserts"],
        error_count=plan["failed"] + plan["id_collisions"],
        warning_count=plan["duplicate_warnings"],
        review_status="REVIEW_REQUIRED" if plan["unresolved_lookups"] or plan["unresolved_parents"] or plan["duplicate_warnings"] else "NO_REVIEW_ITEMS",
        notes=f"Policy {POLICY}. Preview before execution. Existing customers are not changed.",
        report_json=json.dumps(_public_plan(plan)),
    )
    db.add(batch)
    db.flush()
    run = SalesImportRun(
        batch_id=batch.id,
        status="IN PROGRESS",
        scope=POLICY,
        authorized_by_id=actor.id,
        source_sha256=plan["source"]["sha256"],
        mapping_version=MAPPING_VERSION,
        report_sha256=plan["source"]["sha256"],
        statement="Import every missing valid unique Account ID. Do not update, merge, or delete existing customers.",
        expected_inserts=plan["expected_inserts"],
        expected_reviews=plan["duplicate_warnings"],
        expected_rejections=plan["id_collisions"],
        expected_skips=plan["existing_skipped"],
        started_at=_now(),
    )
    db.add(run)
    db.flush()
    try:
        with db.begin_nested():
            counts = _write(db, batch, run, actor, plan)
            _verify_unchanged(db, originals)
            after = _count(db)
            if after != before + counts["INSERTED"]:
                raise RuntimeError("The customer count does not match the inserted Account IDs.")
            if counts["INSERTED"] != plan["expected_inserts"]:
                raise RuntimeError("The insert count does not match the reconciliation preview.")
            reconciliation = _reconcile(db, plan, counts, before, after)
            if not reconciliation["passed"]:
                raise RuntimeError(reconciliation["failure"])
            run.inserted_count = counts["INSERTED"]
            run.skipped_count = counts["EXISTING ACCOUNT — SKIPPED"]
            run.updated_count = 0
            run.review_count = plan["duplicate_warnings"]
            run.rejected_count = counts["ACCOUNT ID COLLISION"]
            run.failed_count = counts["FAILED"]
            run.status = "COMPLETED WITH WARNINGS" if plan["duplicate_warnings"] or plan["unresolved_lookups"] or plan["id_collisions"] or plan["failed"] else "COMPLETED"
            run.reconciliation_status = "RECONCILED WITH WARNINGS" if run.status != "COMPLETED" else "RECONCILED"
            run.reconciliation_json = json.dumps(reconciliation)
            run.completed_at = _now()
            batch.import_executed = True
            batch.dry_run_status = "FULL_UNIVERSE_EXECUTED"
            batch.notes = f"Policy {POLICY}. Inserted missing Account IDs only."
            log_activity(
                db,
                user=actor,
                entity_type=EntityType.import_batch,
                entity_id=batch.id,
                action=ActivityAction.import_completed,
                old_value={"customer_count": before},
                new_value={"action": "full_universe_import", "inserted": counts["INSERTED"], "skipped": counts["EXISTING ACCOUNT — SKIPPED"], "collisions": counts["ACCOUNT ID COLLISION"], "failed": counts["FAILED"], "updated": 0},
                outcome=OUTCOME_SUCCESS,
                module="sales",
                commit=False,
            )
    except Exception as exc:
        db.expire_all()
        run = db.get(SalesImportRun, run.id)
        batch = db.get(SalesImportBatch, batch.id)
        after = _count(db)
        verified = after == before
        run.status = "ROLLED BACK" if verified else "FAILED"
        run.reconciliation_status = "RECONCILIATION FAILED"
        run.error_detail = str(exc)[:2000]
        run.rollback_result = "The uncommitted import was rolled back. The customer count is unchanged." if verified else "The customer count changed. Rollback was not verified."
        batch.import_executed = False
        log_activity(
            db,
            user=actor,
            entity_type=EntityType.import_batch,
            entity_id=batch.id,
            action=ActivityAction.import_completed,
            old_value={"customer_count": before},
            new_value={"action": "full_universe_import_failed", "error": run.error_detail},
            outcome=OUTCOME_FAILURE,
            module="sales",
            commit=False,
        )
        db.commit()
        raise RuntimeError(run.error_detail) from exc
    db.commit()
    db.refresh(batch)
    public = _public_plan(plan)
    public.update(
        {
            "batch_id": str(batch.id),
            "inserted": run.inserted_count,
            "existing_skipped": run.skipped_count,
            "id_collisions": run.rejected_count,
            "failed": run.failed_count,
            "updated": 0,
            "customer_count_before": before,
            "customer_count_after": before + run.inserted_count,
            "status": run.status,
            "reconciliation_status": run.reconciliation_status,
            "import_executed": True,
        }
    )
    return public


def _decision(record: dict, duplicate_ids: set[str], existing: dict[str, dict]) -> dict:
    account_id = record.get("account_id") or ""
    blocking = [
        error
        for error in record.get("errors") or []
        if "parent" not in error.casefold()
    ]
    warnings = list(record.get("warnings") or [])
    duplicate_warnings = [warning for warning in warnings if "name" in warning.casefold() or "domain" in warning.casefold()]
    unresolved_lookups = [warning for warning in warnings if warning.startswith(("Relationship status", "Account type", "Account owner"))]
    unresolved_parent = any("parent" in error.casefold() for error in record.get("errors") or []) or any(
        warning.startswith("Parent") for warning in warnings
    )
    if blocking or account_id in duplicate_ids or not ACCOUNT_ID_PATTERN.fullmatch(account_id):
        outcome = "FAILED"
    elif account_id in existing:
        same_name = _normalize_name(existing[account_id].get("name") or "") == _normalize_name(record.get("company_name") or "")
        outcome = "EXISTING ACCOUNT — SKIPPED" if same_name else "ACCOUNT ID COLLISION"
    else:
        outcome = "INSERTED"
    return {
        "outcome": outcome,
        "account_id": account_id,
        "company_name": record.get("company_name") or "",
        "blocking": blocking,
        "duplicate_warnings": duplicate_warnings,
        "unresolved_lookups": unresolved_lookups,
        "unresolved_parent": unresolved_parent and outcome == "INSERTED",
    }


def _write(db, batch, run, actor, plan) -> dict[str, int]:
    types = {row.name.casefold(): row.id for row in db.scalars(select(SalesAccountType)).all() if row.name}
    statuses = {row.name.casefold(): row.id for row in db.scalars(select(SalesRelationshipStatus)).all() if row.name}
    owners: dict[str, list[UUID]] = {}
    for user in db.scalars(select(User)).all():
        label = f"{user.first_name or ''} {user.last_name or ''}".strip().casefold()
        if label:
            owners.setdefault(label, []).append(user.id)
    counts = Counter()
    for item in plan["rows"]:
        outcome, detail, customer_id = _one(db, actor, item, types, statuses, owners, batch.id)
        counts[outcome] += 1
        db.add(
            SalesImportOutcome(
                run_id=run.id,
                batch_id=batch.id,
                source_row=int(item["record"]["row_number"]),
                account_id=(item["account_id"] or "")[:20],
                company_name=(item["company_name"] or "")[:200],
                outcome=outcome,
                detail=detail,
                customer_id=customer_id,
            )
        )
    db.flush()
    return counts


def _one(db, actor, item, types, statuses, owners, batch_id) -> tuple[str, str, UUID | None]:
    record = item["record"]
    account_id = item["account_id"]
    if item["outcome"] == "FAILED":
        return "FAILED", " ".join(item["blocking"]) or "The Account ID failed the integrity check.", None
    current = db.scalar(select(Customer).where(Customer.code == account_id))
    if current is not None:
        same_name = _normalize_name(current.name) == _normalize_name(record.get("company_name") or "")
        if same_name:
            return "EXISTING ACCOUNT — SKIPPED", "The Account ID already exists. No field was overwritten.", current.id
        return "ACCOUNT ID COLLISION", "The Account ID exists with a different company name. The existing customer was kept.", current.id
    if item["outcome"] != "INSERTED":
        return item["outcome"], "The row was not inserted.", None
    customer = Customer(
        name=record["company_name"].strip(),
        code=account_id,
        website=(record.get("website") or "").strip() or None,
        country=(record.get("country") or "").strip() or None,
        state=(record.get("state") or "").strip() or None,
        city=(record.get("city") or "").strip() or None,
        is_active=True,
    )
    currency = (record.get("currency") or "").strip()
    if re.fullmatch(r"[A-Za-z]{3}", currency):
        customer.default_currency_code = currency.upper()
    db.add(customer)
    db.flush()
    type_name = (record.get("account_type") or "").strip()
    status_name = (record.get("relationship_status") or "").strip()
    owner_name = (record.get("owner") or "").strip()
    type_id = types.get(type_name.casefold()) if type_name else None
    status_id = statuses.get(status_name.casefold()) if status_name else None
    owner_matches = owners.get(owner_name.casefold(), []) if owner_name else []
    owner_id = owner_matches[0] if len(owner_matches) == 1 else None
    notes = (record.get("notes") or "").strip()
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
    flags = []
    if type_name and not type_id:
        flags.append("account type unresolved")
    if status_name and not status_id:
        flags.append("relationship status unresolved")
    if owner_name and not owner_id:
        flags.append("owner unresolved")
    if record.get("parent_account_id"):
        flags.append("parent not linked")
    if item["duplicate_warnings"]:
        flags.append("duplicate warning")
    db.add(
        SalesAccountSource(
            batch_id=batch_id,
            customer_id=customer.id,
            account_id=account_id,
            source_row=int(record["row_number"]),
            source_owner=owner_name[:200],
            owner_status="MAPPED" if owner_id else "UNASSIGNED",
            source_relationship_status=status_name[:200],
            relationship_status_flag="MAPPED" if not status_name or status_id else "UNRESOLVED",
            source_account_type=type_name[:200],
            account_type_flag="MAPPED" if not type_name or type_id else "UNRESOLVED",
            source_parent_account_id=record.get("parent_account_id") or "",
            source_parent_name=(record.get("parent_name") or "")[:200],
            parent_status="NOT_LINKED",
            warnings_text=" ".join(item["duplicate_warnings"]),
            review_flags=", ".join(flags),
        )
    )
    return "INSERTED", "Inserted with the source Account ID. Existing customers were not changed.", customer.id


def _reconcile(db, plan, counts, before, after) -> dict:
    missing = []
    mismatched = []
    for item in plan["rows"]:
        if item["outcome"] != "INSERTED":
            continue
        customer = db.scalar(select(Customer).where(Customer.code == item["account_id"]))
        if customer is None:
            missing.append(item["account_id"])
        elif customer.name != (item["record"].get("company_name") or "").strip():
            mismatched.append(item["account_id"])
    failure = ""
    if missing:
        failure = "An inserted Account ID is missing after the write."
    elif mismatched:
        failure = "An inserted Account ID does not keep the source company name."
    elif counts["INSERTED"] + counts["EXISTING ACCOUNT — SKIPPED"] + counts["ACCOUNT ID COLLISION"] + counts["FAILED"] != plan["source_records"]:
        failure = "The outcome count does not cover every source row."
    return {
        "passed": failure == "",
        "failure": failure,
        "source_records": plan["source_records"],
        "unique_account_ids": plan["unique_account_ids"],
        "inserted": counts["INSERTED"],
        "existing_skipped": counts["EXISTING ACCOUNT — SKIPPED"],
        "id_collisions": counts["ACCOUNT ID COLLISION"],
        "failed": counts["FAILED"],
        "updated": 0,
        "customer_count_before": before,
        "customer_count_after": after,
        "missing_after_import": missing,
        "live_accounts_not_in_source": plan["live_accounts_not_in_source"],
    }


def _verify_unchanged(db: Session, originals: dict) -> None:
    rows = db.scalars(select(Customer).where(Customer.id.in_(list(originals)))).all()
    if len(rows) != len(originals):
        raise RuntimeError("An existing customer disappeared during the import.")
    for customer in rows:
        current = (customer.code, customer.name, customer.website, customer.country, customer.state, customer.city, customer.is_active, customer.notes)
        if current != originals[customer.id]:
            raise RuntimeError(f"Existing customer {customer.code or customer.id} was changed.")


def _public_plan(plan: dict) -> dict:
    return {key: value for key, value in plan.items() if key not in {"rows", "report"}}


def _count(db: Session) -> int:
    return int(db.scalar(select(func.count()).select_from(Customer)) or 0)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
