"""Prepare a supplemental import from approved exceptions. This does not insert customers."""

from __future__ import annotations

import json
from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import ActivityAction, EntityType
from app.models.models import Customer, User
from app.models.sales_import import SalesImportBatch, SalesImportException, SalesLookupMapping
from app.services.activity_service import OUTCOME_SUCCESS, log_activity
from app.services.sales_import_prep import ACCOUNT_ID_PATTERN, MAPPING_VERSION, _cycles, _domain, _normalize_name

RESOLVED_DECISIONS = {
    "MAP TO EXISTING VALUE",
    "MAP TO USER — REQUIRES VALIDATION",
    "KEEP UNMAPPED",
}


def prepare_supplemental(db: Session, source: SalesImportBatch, actor: User) -> dict:
    approved = list(
        db.scalars(
            select(SalesImportException).where(
                SalesImportException.batch_id == source.id,
                SalesImportException.readiness_status == "APPROVED FOR FUTURE IMPORT",
            )
        ).all()
    )
    ready_only = int(
        db.scalar(
            select(func.count()).select_from(SalesImportException).where(
                SalesImportException.batch_id == source.id,
                SalesImportException.readiness_status == "READY FOR FUTURE IMPORT",
            )
        )
        or 0
    )
    if not approved:
        raise ValueError(
            "No account is APPROVED FOR FUTURE IMPORT. "
            f"{ready_only} account(s) are only marked READY FOR FUTURE IMPORT, which is not approval. "
            "The supplemental batch was not created."
        )
    before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    customers = list(db.scalars(select(Customer)).all())
    by_code = {row.code: row for row in customers if row.code}
    by_name: dict[str, list[Customer]] = defaultdict(list)
    by_domain: dict[str, list[Customer]] = defaultdict(list)
    for row in customers:
        if row.name:
            by_name[_normalize_name(row.name)].append(row)
        domain = _domain(row.website or "")
        if domain:
            by_domain[domain].append(row)
    mappings = {
        (row.category, row.source_value): row
        for row in db.scalars(select(SalesLookupMapping).where(SalesLookupMapping.batch_id == source.id)).all()
    }
    seen_ids: dict[str, int] = defaultdict(int)
    for row in approved:
        if row.source_account_id:
            seen_ids[row.source_account_id] += 1
    eligible = []
    excluded = []
    approved_ids = {row.source_account_id for row in approved}
    parent_of = {}
    for row in approved:
        parent = json.loads(row.detail_json or "{}").get("parent_account_id") or ""
        if parent:
            parent_of[row.source_account_id] = parent
    cycles = _cycles(parent_of)
    for row in approved:
        reasons = _reasons(row, seen_ids, by_code, by_name, by_domain, mappings, approved_ids, cycles)
        item = {
            "exception_id": str(row.id),
            "account_id": row.source_account_id,
            "company_name": row.company_name,
            "website": row.website,
            "domain": row.domain_name,
            "country": row.country,
            "reasons": reasons,
        }
        if reasons:
            item["proposed_outcome"] = "Excluded from the supplemental batch."
            excluded.append(item)
        else:
            item["proposed_outcome"] = "Eligible for a later authorized supplemental import. Nothing was written."
            item["resolved_mappings"] = _resolved(row, mappings)
            eligible.append(item)
    report = {
        "supplemental": True,
        "live_write": False,
        "source_batch_id": str(source.id),
        "source_sha256": source.source_sha256,
        "approved_accounts": len(approved),
        "eligible_accounts": len(eligible),
        "excluded_accounts": len(excluded),
        "ready_but_not_approved": ready_only,
        "eligible": eligible,
        "excluded": excluded,
        "import_executed": False,
    }
    batch = SalesImportBatch(
        source_filename=source.source_filename,
        source_sha256=source.source_sha256,
        source_version=source.source_version,
        worksheet_name=source.worksheet_name,
        prepared_by_id=actor.id,
        mapping_version=MAPPING_VERSION,
        validation_status="VALID" if not excluded else "REVIEW",
        dry_run_status="SUPPLEMENTAL_PREPARED",
        import_executed=False,
        source_rows=len(approved),
        valid_rows=len(eligible),
        error_count=len(excluded),
        warning_count=0,
        review_status="NO_REVIEW_ITEMS" if not excluded else "REVIEW_REQUIRED",
        notes=f"Supplemental preparation from batch {source.id}. Not executed.",
        report_json=json.dumps(report),
    )
    db.add(batch)
    db.flush()
    if int(db.scalar(select(func.count()).select_from(Customer)) or 0) != before:
        raise RuntimeError("Supplemental preparation changed the customer count.")
    log_activity(
        db,
        user=actor,
        entity_type=EntityType.import_batch,
        entity_id=batch.id,
        action=ActivityAction.settings_updated,
        new_value={
            "action": "supplemental_batch_prepared",
            "source_batch_id": str(source.id),
            "eligible": len(eligible),
            "excluded": len(excluded),
            "import_executed": False,
        },
        outcome=OUTCOME_SUCCESS,
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(batch)
    report["batch_id"] = str(batch.id)
    return report


def _reasons(row, seen_ids, by_code, by_name, by_domain, mappings, approved_ids, cycles) -> list[str]:
    reasons: list[str] = []
    account_id = row.source_account_id or ""
    if not ACCOUNT_ID_PATTERN.fullmatch(account_id):
        reasons.append("Account ID is not in the form ACC-000000.")
    if seen_ids[account_id] > 1:
        reasons.append("Account ID is repeated in the approved set.")
    if account_id in by_code:
        reasons.append("Account ID already exists on a customer.")
    norm = _normalize_name(row.company_name or "")
    if norm and any((current.code or "") != account_id for current in by_name.get(norm, [])):
        reasons.append("Company name matches an existing customer.")
    domain = row.domain_name or _domain(row.website or "")
    if domain and any((current.code or "") != account_id for current in by_domain.get(domain, [])):
        reasons.append("Website domain matches an existing customer.")
    for category, value in (
        ("relationship_status", row.relationship_status),
        ("account_type", row.account_type),
        ("owner", row.owner_name),
    ):
        if not value:
            continue
        mapping = mappings.get((category, value))
        if mapping is None or mapping.decision not in RESOLVED_DECISIONS or mapping.approval_status != "APPROVED":
            reasons.append(f"{category} value '{value}' has no approved mapping decision.")
    parent = json.loads(row.detail_json or "{}").get("parent_account_id") or ""
    if parent:
        if not ACCOUNT_ID_PATTERN.fullmatch(parent):
            reasons.append("Parent Account ID is not in the form ACC-000000.")
        elif parent == account_id:
            reasons.append("The account is its own parent.")
        elif parent not in by_code and parent not in approved_ids:
            reasons.append("Parent Account ID is not an existing customer or an approved account.")
        elif account_id in cycles:
            reasons.append("The parent relationship is circular.")
    return reasons


def _resolved(row, mappings) -> dict[str, str]:
    resolved = {}
    for category, value in (
        ("relationship_status", row.relationship_status),
        ("account_type", row.account_type),
        ("owner", row.owner_name),
    ):
        mapping = mappings.get((category, value))
        if mapping is not None and mapping.decision in RESOLVED_DECISIONS:
            resolved[category] = mapping.decision
    return resolved
