"""Review sales-import exceptions. This module does not import customers."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.phase115_sales_exception_schema_sync import ensure_phase115_sales_exception_foundation
from app.models.enums import ActivityAction, EntityType
from app.models.models import Customer, User
from app.models.sales import SalesAccountType, SalesRelationshipStatus
from app.models.sales_import import (
    SalesDataCorrection,
    SalesImportBatch,
    SalesImportException,
    SalesImportExceptionAudit,
    SalesImportOutcome,
    SalesImportRun,
    SalesLookupMapping,
)
from app.services.activity_service import OUTCOME_SUCCESS, log_activity

CLASSIFICATIONS = {
    "READY FOR FUTURE IMPORT",
    "REQUIRES DATA CORRECTION",
    "DUPLICATE REVIEW",
    "EXISTING ACCOUNT",
    "KEEP OUT OF IMPORT",
    "REQUIRES ADDITIONAL RESEARCH",
}
MAPPING_DECISIONS = {
    "MAP TO EXISTING VALUE",
    "CREATE NEW LOOKUP VALUE — REQUIRES AUTHORIZATION",
    "MAP TO USER — REQUIRES VALIDATION",
    "KEEP UNMAPPED",
    "REQUIRES REVIEW",
}


def open_batch_review(db: Session, batch: SalesImportBatch, actor: User) -> dict:
    ensure_phase115_sales_exception_foundation(db.get_bind())
    before = _customer_count(db)
    report = json.loads(batch.report_json)
    outcomes = {
        row.account_id: row
        for row in db.scalars(select(SalesImportOutcome).where(SalesImportOutcome.batch_id == batch.id)).all()
    }
    present = set(db.scalars(select(Customer.code).where(Customer.code.is_not(None))).all())
    existing_exceptions = {
        row.source_account_id
        for row in db.scalars(select(SalesImportException).where(SalesImportException.batch_id == batch.id)).all()
    }
    created = 0
    for row in report["records"]:
        if row["classification"] == "NEW RECORD":
            continue
        account_id = (row.get("account_id") or "")[:20]
        if not account_id or account_id in existing_exceptions:
            continue
        categories = _categories(row)
        category = "MULTIPLE EXCEPTIONS" if len(categories) > 1 else categories[0]
        outcome = outcomes.get(account_id)
        exception = SalesImportException(
            batch_id=batch.id,
            outcome_id=None if outcome is None else outcome.id,
            source_account_id=account_id,
            company_name=(row.get("company_name") or "")[:200],
            category=category,
            categories_json=json.dumps(categories),
            reason=_reason(row),
            source_filename=batch.source_filename,
            worksheet_name=batch.worksheet_name,
            source_row=int(row["row_number"]),
            application_status="IN APPLICATION" if account_id in present else "NOT IN APPLICATION",
            recommended_action=_recommendation(categories),
            severity=_severity(categories),
            website=(row.get("website") or "")[:255],
            domain_name=_domain(row.get("website") or "")[:255],
            country=(row.get("country") or "")[:100],
            state=(row.get("state") or "")[:100],
            city=(row.get("city") or "")[:100],
            relationship_status=(row.get("relationship_status") or "")[:120],
            account_type=(row.get("account_type") or "")[:120],
            owner_name=(row.get("owner") or "")[:120],
            detail_json=json.dumps(
                {
                    "classification": row["classification"],
                    "warnings": row.get("warnings") or [],
                    "errors": row.get("errors") or [],
                    "collisions": row.get("collisions") or [],
                    "parent_account_id": row.get("parent_account_id") or "",
                }
            ),
        )
        db.add(exception)
        db.flush()
        _audit(db, exception, actor, "exception_opened", None, category, "Opened from the import report. No customer was created.")
        created += 1
    mappings = _open_mappings(db, batch, report)
    if _customer_count(db) != before:
        raise RuntimeError("Opening exceptions changed the customer count.")
    log_activity(
        db,
        user=actor,
        entity_type=EntityType.import_batch,
        entity_id=batch.id,
        action=ActivityAction.settings_updated,
        new_value={"action": "sales_exceptions_opened", "created": created, "mappings": mappings},
        outcome=OUTCOME_SUCCESS,
        module="sales",
        commit=False,
    )
    db.commit()
    return {"created": created, "mappings": mappings, "customer_count_unchanged": True}


def summary(db: Session, batch_id: UUID | None = None) -> dict:
    ensure_phase115_sales_exception_foundation(db.get_bind())
    stmt = select(SalesImportException)
    if batch_id is not None:
        stmt = stmt.where(SalesImportException.batch_id == batch_id)
    rows = list(db.scalars(stmt).all())
    by_category: dict[str, int] = {}
    by_status: dict[str, int] = {}
    by_readiness: dict[str, int] = {}
    for row in rows:
        by_category[row.category] = by_category.get(row.category, 0) + 1
        by_status[row.resolution_status] = by_status.get(row.resolution_status, 0) + 1
        by_readiness[row.readiness_status] = by_readiness.get(row.readiness_status, 0) + 1
    return {
        "total": len(rows),
        "by_category": by_category,
        "by_status": by_status,
        "by_readiness": by_readiness,
        "unassigned": sum(1 for row in rows if row.owner_user_id is None),
        "requiring_review": sum(1 for row in rows if row.readiness_status == "NOT REVIEWED"),
        "resolved": sum(1 for row in rows if row.resolution_status == "RESOLVED"),
        "outstanding": sum(1 for row in rows if row.resolution_status != "RESOLVED"),
        "import_executed_by_this_review": False,
    }


def list_exceptions(db: Session, **filters) -> list[SalesImportException]:
    ensure_phase115_sales_exception_foundation(db.get_bind())
    stmt = select(SalesImportException).order_by(SalesImportException.source_account_id)
    if filters.get("category"):
        stmt = stmt.where(SalesImportException.category == filters["category"])
    if filters.get("resolution_status"):
        stmt = stmt.where(SalesImportException.resolution_status == filters["resolution_status"])
    if filters.get("readiness_status"):
        stmt = stmt.where(SalesImportException.readiness_status == filters["readiness_status"])
    if filters.get("account_id"):
        stmt = stmt.where(SalesImportException.source_account_id == filters["account_id"])
    if filters.get("company_name"):
        stmt = stmt.where(SalesImportException.company_name.ilike(f"%{filters['company_name'].strip()}%"))
    if filters.get("owner_user_id"):
        stmt = stmt.where(SalesImportException.owner_user_id == filters["owner_user_id"])
    if filters.get("batch_id"):
        stmt = stmt.where(SalesImportException.batch_id == filters["batch_id"])
    if filters.get("severity"):
        stmt = stmt.where(SalesImportException.severity == filters["severity"])
    return list(db.scalars(stmt.limit(500)).all())


def assign_exception(db: Session, row: SalesImportException, actor: User, owner: User) -> SalesImportException:
    previous = None if row.owner_user_id is None else str(row.owner_user_id)
    row.owner_user_id = owner.id
    if row.resolution_status == "OPEN":
        row.resolution_status = "IN_REVIEW"
        row.readiness_status = "REVIEW IN PROGRESS"
    _audit(db, row, actor, "exception_assigned", previous, str(owner.id), "Reviewer assigned. No customer was imported.")
    db.commit()
    db.refresh(row)
    return row


def classify_exception(db: Session, row: SalesImportException, actor: User, classification: str, notes: str) -> SalesImportException:
    if classification not in CLASSIFICATIONS:
        raise ValueError("Choose a review classification.")
    if len(notes.strip()) < 10:
        raise ValueError("Record a review note of at least 10 characters.")
    previous = row.classification
    row.classification = classification
    row.resolution_notes = notes.strip()
    row.reviewed_at = _now()
    row.resolution_status = "RESOLVED" if classification == "KEEP OUT OF IMPORT" else "IN_REVIEW"
    row.readiness_status = {
        "READY FOR FUTURE IMPORT": "READY FOR FUTURE IMPORT",
        "KEEP OUT OF IMPORT": "NOT TO BE IMPORTED",
        "REQUIRES DATA CORRECTION": "BLOCKED",
        "DUPLICATE REVIEW": "BLOCKED",
        "EXISTING ACCOUNT": "BLOCKED",
        "REQUIRES ADDITIONAL RESEARCH": "REVIEW IN PROGRESS",
    }[classification]
    _audit(db, row, actor, "exception_classified", previous, classification, notes.strip())
    db.commit()
    db.refresh(row)
    return row


def approve_for_future_import(db: Session, row: SalesImportException, actor: User, statement: str) -> SalesImportException:
    if row.readiness_status != "READY FOR FUTURE IMPORT":
        raise ValueError("Approve only a row already classified as ready for a future import.")
    if "future import" not in statement.casefold() or len(statement.strip()) < 20:
        raise ValueError("The approval must say that this is for a future import.")
    before = _customer_count(db)
    row.readiness_status = "APPROVED FOR FUTURE IMPORT"
    row.resolution_status = "RESOLVED"
    row.reviewed_at = _now()
    _audit(db, row, actor, "future_import_approved", "READY FOR FUTURE IMPORT", "APPROVED FOR FUTURE IMPORT", statement.strip())
    if _customer_count(db) != before:
        raise RuntimeError("Approval changed the customer count.")
    db.commit()
    db.refresh(row)
    return row


def decide_mapping(db: Session, row: SalesLookupMapping, actor: User, decision: str, target_label: str, notes: str) -> SalesLookupMapping:
    if decision not in MAPPING_DECISIONS:
        raise ValueError("Choose a mapping decision.")
    if len(notes.strip()) < 10:
        raise ValueError("Record a mapping note of at least 10 characters.")
    label = target_label.strip()
    if decision == "MAP TO EXISTING VALUE":
        names = _lookup_names(db, row.category)
        if label.casefold() not in names:
            raise ValueError("Map only to a configured lookup value.")
    elif decision == "MAP TO USER — REQUIRES VALIDATION":
        users = {
            f"{user.first_name or ''} {user.last_name or ''}".strip().casefold()
            for user in db.scalars(select(User)).all()
        }
        if label.casefold() not in users or not label:
            raise ValueError("Map an owner only to an existing user's exact name.")
    elif decision == "CREATE NEW LOOKUP VALUE — REQUIRES AUTHORIZATION":
        if row.category == "owner":
            raise ValueError("An owner mapping cannot create a user.")
        row.approval_status = "PENDING"
    elif decision == "KEEP UNMAPPED":
        label = ""
        row.approval_status = "APPROVED"
    else:
        row.approval_status = "NOT REQUESTED"
    if decision == "MAP TO EXISTING VALUE":
        row.approval_status = "APPROVED"
    if decision.startswith("MAP TO USER"):
        row.approval_status = "APPROVED"
    previous = row.decision
    row.decision = decision
    row.target_label = label or None
    row.reviewer_id = actor.id
    row.notes = notes.strip()
    types_before = _lookup_count(db)
    users_before = int(db.scalar(select(func.count()).select_from(User)) or 0)
    if _lookup_count(db) != types_before or int(db.scalar(select(func.count()).select_from(User)) or 0) != users_before:
        raise RuntimeError("A mapping decision created a lookup or a user.")
    log_activity(
        db,
        user=actor,
        entity_type=EntityType.import_batch,
        entity_id=row.batch_id,
        action=ActivityAction.settings_updated,
        old_value=previous,
        new_value={"action": "lookup_mapping_decided", "source_value": row.source_value, "decision": decision, "target": row.target_label},
        outcome=OUTCOME_SUCCESS,
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(row)
    return row


def propose_correction(db: Session, row: SalesImportException, actor: User, field_name: str, proposed_value: str, reason: str) -> SalesDataCorrection:
    if len(reason.strip()) < 10 or not proposed_value.strip() or not field_name.strip():
        raise ValueError("A correction needs a field, a proposed value, and a reason.")
    original = {
        "relationship_status": row.relationship_status,
        "account_type": row.account_type,
        "owner_name": row.owner_name,
        "website": row.website,
        "country": row.country,
        "parent_account_id": json.loads(row.detail_json).get("parent_account_id", ""),
    }.get(field_name.strip(), "")
    correction = SalesDataCorrection(
        exception_id=row.id,
        field_name=field_name.strip()[:60],
        original_value=original,
        proposed_value=proposed_value.strip(),
        reason=reason.strip(),
        reviewer_id=actor.id,
    )
    db.add(correction)
    _audit(db, row, actor, "correction_proposed", original, proposed_value.strip(), reason.strip())
    db.commit()
    db.refresh(correction)
    return correction


def set_parent(db: Session, customer: Customer, parent_id: UUID | None, actor: User) -> Customer:
    ensure_phase115_sales_exception_foundation(db.get_bind())
    if parent_id == customer.id:
        raise ValueError("An account cannot be its own parent.")
    if parent_id is not None:
        parent = db.get(Customer, parent_id)
        if parent is None:
            raise ValueError("The parent account was not found.")
        seen = {customer.id}
        current = parent.id
        while current is not None:
            if current in seen:
                raise ValueError("That parent would make a circular relationship.")
            seen.add(current)
            current = db.get(Customer, current).parent_customer_id
    previous = None if customer.parent_customer_id is None else str(customer.parent_customer_id)
    customer.parent_customer_id = parent_id
    log_activity(
        db,
        user=actor,
        entity_type=EntityType.customer,
        entity_id=customer.id,
        action=ActivityAction.customer_updated,
        old_value=previous,
        new_value=None if parent_id is None else str(parent_id),
        outcome=OUTCOME_SUCCESS,
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(customer)
    return customer


def account_context(db: Session, customer: Customer) -> dict:
    ensure_phase115_sales_exception_foundation(db.get_bind())
    parent = None if customer.parent_customer_id is None else db.get(Customer, customer.parent_customer_id)
    children = list(db.scalars(select(Customer).where(Customer.parent_customer_id == customer.id).order_by(Customer.name)).all())
    outcome = None
    if customer.code:
        outcome = db.scalar(
            select(SalesImportOutcome).where(
                SalesImportOutcome.account_id == customer.code,
                SalesImportOutcome.outcome == "INSERTED",
            )
        )
    batch = None if outcome is None else db.get(SalesImportBatch, outcome.batch_id)
    run = None if batch is None else db.scalar(select(SalesImportRun).where(SalesImportRun.batch_id == batch.id))
    exceptions = []
    if customer.code:
        exceptions = list(
            db.scalars(select(SalesImportException).where(SalesImportException.source_account_id == customer.code)).all()
        )
    return {
        "account_id": customer.code,
        "company_name": customer.name,
        "website": customer.website,
        "domain": _domain(customer.website or ""),
        "country": customer.country,
        "state": customer.state,
        "city": customer.city,
        "region": None,
        "industry": None,
        "parent": None if parent is None else {"id": parent.id, "account_id": parent.code, "company_name": parent.name},
        "subsidiaries": [{"id": row.id, "account_id": row.code, "company_name": row.name} for row in children],
        "import_batch": None if batch is None else {
            "batch_id": batch.id,
            "source_filename": batch.source_filename,
            "source_sha256": batch.source_sha256,
            "outcome": outcome.outcome,
            "imported_at": None if run is None else run.completed_at,
        },
        "exceptions": [
            {"id": row.id, "category": row.category, "readiness_status": row.readiness_status, "resolution_status": row.resolution_status}
            for row in exceptions
        ],
    }


def exception_detail(db: Session, row: SalesImportException) -> dict:
    related = []
    if row.domain_name:
        related = [
            {"account_id": customer.code, "company_name": customer.name}
            for customer in db.scalars(select(Customer).where(Customer.website.ilike(f"%{row.domain_name}%"))).all()
            if customer.code
        ][:10]
    audits = list(
        db.scalars(
            select(SalesImportExceptionAudit)
            .where(SalesImportExceptionAudit.exception_id == row.id)
            .order_by(SalesImportExceptionAudit.created_at)
        ).all()
    )
    corrections = list(db.scalars(select(SalesDataCorrection).where(SalesDataCorrection.exception_id == row.id)).all())
    payload = _public_exception(row)
    payload["related_accounts"] = related
    payload["detail"] = json.loads(row.detail_json)
    payload["audit"] = [
        {"action": item.action, "actor_id": item.actor_id, "old_value": item.old_value, "new_value": item.new_value, "reason": item.reason, "created_at": item.created_at}
        for item in audits
    ]
    payload["corrections"] = [
        {
            "id": item.id,
            "field_name": item.field_name,
            "original_value": item.original_value,
            "proposed_value": item.proposed_value,
            "reason": item.reason,
            "approval_status": item.approval_status,
            "applied_at": item.applied_at,
        }
        for item in corrections
    ]
    return payload


def _public_exception(row: SalesImportException) -> dict:
    return {
        "id": row.id,
        "batch_id": row.batch_id,
        "outcome_id": row.outcome_id,
        "source_account_id": row.source_account_id,
        "company_name": row.company_name,
        "category": row.category,
        "categories": json.loads(row.categories_json),
        "reason": row.reason,
        "source_filename": row.source_filename,
        "worksheet_name": row.worksheet_name,
        "source_row": row.source_row,
        "application_status": row.application_status,
        "resolution_status": row.resolution_status,
        "classification": row.classification,
        "readiness_status": row.readiness_status,
        "severity": row.severity,
        "owner_user_id": row.owner_user_id,
        "reviewed_at": row.reviewed_at,
        "resolution_notes": row.resolution_notes,
        "recommended_action": row.recommended_action,
        "website": row.website,
        "domain": row.domain_name,
        "country": row.country,
        "state": row.state,
        "city": row.city,
        "relationship_status": row.relationship_status,
        "account_type": row.account_type,
        "owner_name": row.owner_name,
    }


def public_mapping(row: SalesLookupMapping) -> dict:
    return {
        "id": row.id,
        "batch_id": row.batch_id,
        "category": row.category,
        "source_value": row.source_value,
        "occurrence_count": row.occurrence_count,
        "candidates": json.loads(row.candidates_json),
        "suggested_value": row.suggested_value,
        "confidence": row.confidence,
        "decision": row.decision,
        "target_label": row.target_label,
        "reviewer_id": row.reviewer_id,
        "notes": row.notes,
        "approval_status": row.approval_status,
    }


def _open_mappings(db: Session, batch: SalesImportBatch, report: dict) -> int:
    statuses = {row.name.casefold(): row.name for row in db.scalars(select(SalesRelationshipStatus)).all() if row.name}
    types = {row.name.casefold(): row.name for row in db.scalars(select(SalesAccountType)).all() if row.name}
    users = {
        f"{row.first_name or ''} {row.last_name or ''}".strip().casefold(): f"{row.first_name or ''} {row.last_name or ''}".strip()
        for row in db.scalars(select(User)).all()
    }
    buckets = {
        "relationship_status": {},
        "account_type": {},
        "owner": {},
    }
    for row in report["records"]:
        if row["classification"] == "NEW RECORD":
            continue
        warnings = " ".join(row.get("warnings") or [])
        if "Relationship status" in warnings and row.get("relationship_status"):
            buckets["relationship_status"][row["relationship_status"]] = buckets["relationship_status"].get(row["relationship_status"], 0) + 1
        if "Account type" in warnings and row.get("account_type"):
            buckets["account_type"][row["account_type"]] = buckets["account_type"].get(row["account_type"], 0) + 1
        if "Account owner" in warnings and row.get("owner"):
            buckets["owner"][row["owner"]] = buckets["owner"].get(row["owner"], 0) + 1
    catalogs = {"relationship_status": statuses, "account_type": types, "owner": users}
    created = 0
    for category, values in buckets.items():
        for value, count in values.items():
            existing = db.scalar(
                select(SalesLookupMapping).where(
                    SalesLookupMapping.batch_id == batch.id,
                    SalesLookupMapping.category == category,
                    SalesLookupMapping.source_value == value[:200],
                )
            )
            exact = catalogs[category].get(value.casefold())
            if existing is None:
                db.add(
                    SalesLookupMapping(
                        batch_id=batch.id,
                        category=category,
                        source_value=value[:200],
                        occurrence_count=count,
                        candidates_json=json.dumps([] if exact is None else [exact]),
                        suggested_value=exact,
                        confidence="exact" if exact else "none",
                        notes=None if exact else "No configured value has this exact name. A similar name was not used as a mapping.",
                    )
                )
                created += 1
            else:
                existing.occurrence_count = count
    return created


def _categories(row: dict) -> list[str]:
    found: list[str] = []
    for warning in row.get("warnings") or []:
        if warning.startswith("Relationship status"):
            found.append("UNMATCHED RELATIONSHIP STATUS")
        elif warning.startswith("Account type"):
            found.append("UNMATCHED ACCOUNT TYPE")
        elif warning.startswith("Account owner"):
            found.append("UNMATCHED OWNER")
        elif "website domain" in warning:
            found.append("DUPLICATE DOMAIN")
        elif "company name" in warning:
            found.append("DUPLICATE COMPANY")
        elif "different name" in warning:
            found.append("IDENTITY CONFLICT")
    for error in row.get("errors") or []:
        if error.startswith("Parent") or "parent" in error.casefold():
            found.append("INVALID PARENT ID")
    for item in row.get("collisions") or []:
        if str(item.get("collision_type", "")).startswith("existing"):
            found.append("EXISTING ACCOUNT COLLISION")
    unique = list(dict.fromkeys(found))
    return unique or ["OTHER"]


def _reason(row: dict) -> str:
    parts = list(row.get("errors") or []) + list(row.get("warnings") or [])
    return " ".join(parts) or row.get("proposed_outcome") or "Held for review."


def _recommendation(categories: list[str]) -> str:
    if "INVALID PARENT ID" in categories:
        return "Correct the parent Account ID in a future source. Do not invent a parent."
    if "EXISTING ACCOUNT COLLISION" in categories or "IDENTITY CONFLICT" in categories:
        return "Compare the source account with the existing customer. Do not overwrite or merge."
    if "DUPLICATE DOMAIN" in categories or "DUPLICATE COMPANY" in categories:
        return "Review both Account IDs. Do not merge them."
    if any(item.startswith("UNMATCHED") for item in categories):
        return "Record a lookup or owner decision before a future import. Do not create the missing value automatically."
    return "Review the source row before any future import."


def _severity(categories: list[str]) -> str:
    if "INVALID PARENT ID" in categories or "IDENTITY CONFLICT" in categories:
        return "high"
    if "DUPLICATE DOMAIN" in categories or "EXISTING ACCOUNT COLLISION" in categories:
        return "medium"
    return "low"


def _lookup_names(db: Session, category: str) -> set[str]:
    model = SalesRelationshipStatus if category == "relationship_status" else SalesAccountType
    return {row.name.casefold() for row in db.scalars(select(model)).all() if row.name}


def _lookup_count(db: Session) -> int:
    return int(db.scalar(select(func.count()).select_from(SalesAccountType)) or 0) + int(
        db.scalar(select(func.count()).select_from(SalesRelationshipStatus)) or 0
    )


def _audit(db, row, actor, action, old_value, new_value, reason) -> None:
    db.add(
        SalesImportExceptionAudit(
            exception_id=row.id,
            actor_id=actor.id,
            action=action,
            old_value=old_value,
            new_value=new_value,
            reason=reason,
        )
    )


def _customer_count(db: Session) -> int:
    return int(db.scalar(select(func.count()).select_from(Customer)) or 0)


def _domain(website: str) -> str:
    text = website.strip()
    if not text:
        return ""
    host = (urlparse(text if "://" in text else f"https://{text}").hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
