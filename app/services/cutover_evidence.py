"""Operational evidence and named approvals for the Phase 12 package.

Seeding a requirement records that the evidence is still needed. It does not
submit, verify, or approve anything. Finance data, ticket data, and files are
not migrated by this module.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import get_role_name, normalize_role_name
from app.models.cutover_review import (
    CutoverApproval,
    CutoverEvidenceRequirement,
    CutoverEvidenceSubmission,
    CutoverReviewPackage,
)
from app.models.enums import EntityType, NotificationType
from app.models.models import User
from app.services.notification_service import create_notification

EVIDENCE_STATUSES = {
    "NOT_REQUESTED",
    "REQUESTED",
    "IN_PROGRESS",
    "SUBMITTED",
    "UNDER_REVIEW",
    "VERIFIED",
    "REJECTED",
    "BLOCKED",
    "NOT_APPLICABLE",
}
KINDS = {
    "document",
    "file_reference",
    "link",
    "explanation",
    "test_report",
    "screenshot",
    "structured_result",
}

# code, category, requirement, description, prerequisite, risk, critical
REQUIREMENTS: tuple[tuple[str, str, str, str, str, str | None, bool], ...] = (
    ("EV-SEC-01", "security", "Role and permission validation", "Record the role matrix used for cutover access. No sign-off is included.", "CP-13", None, True),
    ("EV-SEC-02", "security", "Impersonation controls", "Phase 12 limited admin impersonation to the same tenant. Named acceptance is still outstanding.", "CP-05", "R-IMP", True),
    ("EV-SEC-03", "security", "Authentication", "Record how cutover operators authenticate. This row is not that record.", "CP-13", None, True),
    ("EV-SEC-04", "security", "Authorization", "Record authorization checks for tenant-scoped reads and writes.", "CP-04", None, True),
    ("EV-SEC-05", "security", "Administrative access", "Name the administrator accounts that would be used during a future cutover.", "CP-13", None, True),
    ("EV-SEC-06", "security", "Audit logging", "Show that material cutover actions are audited. This requirement is not itself an audit sign-off.", "CP-19", None, True),
    ("EV-SEC-07", "security", "Service accounts", "Identify service accounts and confirm none are used as human approvers.", "CP-04", None, True),
    ("EV-SEC-08", "security", "Security exceptions", "List accepted exceptions, including the single-company bind residual, with the accepting person.", "CP-05", "R-BIND", True),
    ("EV-SEC-09", "security", "Security sign-off", "A security reviewer must sign. Assignment of an owner is not this sign-off.", "CP-05", None, True),
    ("EV-TEN-01", "tenant_isolation", "Tenant access restrictions", "Evidence from the isolated tenant tests. A passing test does not auto-verify this row.", "CP-04", None, True),
    ("EV-TEN-02", "tenant_isolation", "API tenant filtering", "Show API reads stay inside the caller's tenant.", "CP-04", None, True),
    ("EV-TEN-03", "tenant_isolation", "Database tenant isolation", "Show row-level security for the application role. The migration role is not that proof.", "CP-04", None, True),
    ("EV-TEN-04", "tenant_isolation", "File and attachment access", "No file migration has been performed. Record the file-access check separately.", "CP-16", None, True),
    ("EV-TEN-05", "tenant_isolation", "User access", "Show a user from one tenant cannot read another tenant's rows.", "CP-13", None, True),
    ("EV-TEN-06", "tenant_isolation", "Background job isolation", "Show a queued job runs under the tenant stored on the job.", "CP-04", None, True),
    ("EV-TEN-07", "tenant_isolation", "Cross-tenant authorization", "Show cross-tenant identifiers are rejected.", "CP-04", None, True),
    ("EV-BKP-01", "backup_recovery", "Backup procedure", "Write the backup procedure. Phase 12 did not accept a production backup.", "CP-09", None, True),
    ("EV-BKP-02", "backup_recovery", "Backup ownership", "Name the person accountable for the backup.", "CP-09", None, True),
    ("EV-BKP-03", "backup_recovery", "Backup location and protection", "Record where the backup is stored and who can read it.", "CP-09", None, True),
    ("EV-BKP-04", "backup_recovery", "Backup integrity", "Record the integrity check for the backup that would be used.", "CP-09", None, True),
    ("EV-BKP-05", "backup_recovery", "Restore procedure", "Write the restore procedure. A procedure document is not a completed restore.", "CP-10", None, True),
    ("EV-BKP-06", "backup_recovery", "Restore test", "A restore test has not been recorded for the cutover database.", "CP-10", None, True),
    ("EV-BKP-07", "backup_recovery", "Restore test results", "Attach the restore test result. None is on file.", "CP-10", None, True),
    ("EV-BKP-08", "backup_recovery", "Recovery point objective", "Record the recovery point objective if one has been agreed.", "CP-10", None, False),
    ("EV-BKP-09", "backup_recovery", "Recovery time objective", "Record the recovery time objective if one has been agreed.", "CP-10", None, False),
    ("EV-BKP-10", "backup_recovery", "Recovery escalation", "Name the escalation path if restore fails.", "CP-19", None, True),
    ("EV-OPS-01", "cutover_operations", "Cutover runbook", "The runbook is not an authorization to execute a cutover.", "CP-02", None, True),
    ("EV-OPS-02", "cutover_operations", "Cutover scope", "Define the tenant, database, and file scope. File migration is out of the current scope.", "CP-02", None, True),
    ("EV-OPS-03", "cutover_operations", "Write freeze procedure", "Document who starts and ends a write freeze.", "CP-06", None, True),
    ("EV-OPS-04", "cutover_operations", "Change control", "Record the change-control ticket. None is linked yet.", "CP-01", None, True),
    ("EV-OPS-05", "cutover_operations", "Operational responsibilities", "Name the operator for each cutover step.", "CP-20", None, True),
    ("EV-OPS-06", "cutover_operations", "Monitoring during cutover", "List the checks an operator would watch. This is not a monitoring sign-off.", "CP-18", None, False),
    ("EV-OPS-07", "cutover_operations", "Incident escalation", "Name the incident channel and the person who can halt the work.", "CP-19", None, True),
    ("EV-OPS-08", "cutover_operations", "Rollback procedure", "Document rollback. Phase 12 did not verify a rollback drill.", "CP-11", None, True),
    ("EV-OPS-09", "cutover_operations", "Communication plan", "List who is told before, during, and after a future cutover.", "CP-02", None, False),
    ("EV-OPS-10", "cutover_operations", "Support plan", "Name the support owner for the first business period after a future cutover.", "CP-18", None, False),
    ("EV-DAT-01", "data_integrity", "Snapshot validation", "The 2026-11-27 snapshot is historical. A freeze snapshot is not on file.", "CP-08", None, True),
    ("EV-DAT-02", "data_integrity", "Database integrity", "Record the integrity check of the freeze copy.", "CP-08", None, True),
    ("EV-DAT-03", "data_integrity", "Reconciliation methodology", "Write the reconciliation method for the freeze snapshot.", "CP-17", None, True),
    ("EV-DAT-04", "data_integrity", "Validation scope", "List the tables and files in the validation scope.", "CP-17", None, True),
    ("EV-DAT-05", "data_integrity", "Data ownership", "Name the data owner for the single-company tenant.", "CP-03", None, True),
    ("EV-DAT-06", "data_integrity", "Data acceptance criteria", "Write the acceptance criteria. Criteria text is not acceptance.", "CP-17", None, True),
    ("EV-DAT-07", "data_integrity", "Finance migration status", "Finance data has not been migrated. Acknowledgement must be submitted by a person.", "CP-14", None, True),
    ("EV-DAT-08", "data_integrity", "Ticket migration status", "Ticket data has not been migrated. Acknowledgement must be submitted by a person.", "CP-15", None, True),
    ("EV-DAT-09", "data_integrity", "File migration status", "No file migration has been performed. Acknowledgement must be submitted by a person.", "CP-16", None, True),
    ("EV-APP-01", "application_operations", "Application health checks", "Define the application health checks.", "CP-12", None, False),
    ("EV-APP-02", "application_operations", "API health checks", "Define the API health checks.", "CP-12", None, False),
    ("EV-APP-03", "application_operations", "Monitoring", "Define the monitoring source.", "CP-18", None, False),
    ("EV-APP-04", "application_operations", "Error logging", "Define where operator errors are read.", "CP-18", None, False),
    ("EV-APP-05", "application_operations", "Performance monitoring", "Define the performance signals.", "CP-18", None, False),
    ("EV-APP-06", "application_operations", "Availability monitoring", "Define the availability check.", "CP-18", None, False),
    ("EV-APP-07", "application_operations", "Incident handling", "Define how an incident is opened during a future cutover.", "CP-19", None, True),
    ("EV-APP-08", "application_operations", "Support ownership", "Name the support owner.", "CP-18", None, False),
)

APPROVALS: tuple[tuple[str, str, str, str, str | None], ...] = (
    ("AP-TEC", "technical", "Technical readiness approval", "CP-04", "EV-TEN-03"),
    ("AP-SEC", "security", "Security approval", "CP-05", "EV-SEC-09"),
    ("AP-OPS", "operations", "Operations approval", "CP-06", "EV-OPS-03"),
    ("AP-DAT", "data_integrity", "Data integrity approval", "CP-17", "EV-DAT-03"),
    ("AP-BUS", "business", "Business approval", "CP-01", "EV-OPS-04"),
    ("AP-CUT", "cutover_authorization", "Separate written cutover authorization", "CP-01", "EV-OPS-04"),
)


def seed_register(db: Session, package: CutoverReviewPackage) -> None:
    existing = db.scalar(
        select(CutoverEvidenceRequirement.id)
        .where(CutoverEvidenceRequirement.package_id == package.id)
        .limit(1)
    )
    if existing is not None:
        return
    for code, category, requirement, description, prerequisite, risk, critical in REQUIREMENTS:
        db.add(
            CutoverEvidenceRequirement(
                package_id=package.id,
                evidence_code=code,
                category=category,
                requirement=requirement,
                description=description,
                prerequisite_id=prerequisite,
                risk_id=risk,
                critical=critical,
                assignment_status="UNASSIGNED",
                status="NOT_REQUESTED",
                verification_status="PENDING_REVIEW",
                latest_version=0,
            )
        )
    for code, category, requirement, prerequisite, related in APPROVALS:
        db.add(
            CutoverApproval(
                package_id=package.id,
                approval_code=code,
                category=category,
                requirement=requirement,
                status="NOT_ASSIGNED",
                related_prerequisite=prerequisite,
                related_evidence_code=related,
            )
        )
    db.flush()


def _package(db: Session, actor: User) -> CutoverReviewPackage:
    from app.services.cutover_review import ensure_package

    return ensure_package(db, actor)


def _is_admin(db: Session, user: User) -> bool:
    return normalize_role_name(get_role_name(db, user)) == normalize_role_name("Admin")


def _require_admin(db: Session, actor: User) -> None:
    if not _is_admin(db, actor):
        raise HTTPException(status_code=403, detail="An administrator is required for this action.")


def _user(db: Session, actor: User, user_id: uuid.UUID) -> User:
    target = db.get(User, user_id)
    if target is None or not target.is_active or target.tenant_id != actor.tenant_id:
        raise HTTPException(status_code=404, detail="No active user was found in this tenant.")
    return target


def _requirement(db: Session, package_id: uuid.UUID, code: str) -> CutoverEvidenceRequirement:
    row = db.scalar(
        select(CutoverEvidenceRequirement).where(
            CutoverEvidenceRequirement.package_id == package_id,
            CutoverEvidenceRequirement.evidence_code == code,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Evidence requirement was not found.")
    return row


def _approval(db: Session, package_id: uuid.UUID, code: str) -> CutoverApproval:
    row = db.scalar(
        select(CutoverApproval).where(
            CutoverApproval.package_id == package_id,
            CutoverApproval.approval_code == code,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Approval was not found.")
    return row


def _audit(db: Session, actor: User, package: CutoverReviewPackage, action: str, ref: str, previous: str | None, new: str | None, reason: str | None) -> None:
    from app.services.cutover_review import _audit as write_audit

    write_audit(
        db,
        actor=actor,
        package_id=package.id,
        action=action,
        record_ref=ref,
        previous_state=previous,
        new_state=new,
        reason=reason,
    )


def _changed(db: Session, actor: User, package: CutoverReviewPackage, reason: str) -> None:
    from app.services.cutover_review import mark_package_changed, sync_prerequisite_evidence

    sync_prerequisite_evidence(db, package.id)
    mark_package_changed(db, actor, package, reason=reason)


def _notify(db: Session, user_id: uuid.UUID, title: str, message: str) -> None:
    create_notification(
        db,
        user_id=user_id,
        notification_type=NotificationType.pending_approval,
        title=title[:200],
        message=message,
        entity_type=EntityType.settings,
        send_email=False,
        commit=False,
    )


def _overdue(row: CutoverEvidenceRequirement, now: datetime) -> bool:
    if row.due_at is None or row.status in {"VERIFIED", "NOT_APPLICABLE"}:
        return False
    due = row.due_at
    current = now
    if due.tzinfo is None:
        current = now.replace(tzinfo=None)
    return due < current


def collection_summary(db: Session, package_id: uuid.UUID) -> dict:
    requirements = list(
        db.scalars(
            select(CutoverEvidenceRequirement)
            .where(CutoverEvidenceRequirement.package_id == package_id)
            .order_by(CutoverEvidenceRequirement.evidence_code)
        ).all()
    )
    approvals = list(
        db.scalars(
            select(CutoverApproval)
            .where(CutoverApproval.package_id == package_id)
            .order_by(CutoverApproval.approval_code)
        ).all()
    )
    now = datetime.now(UTC)
    overdue = [row for row in requirements if _overdue(row, now)]
    critical = [row for row in requirements if row.critical]
    critical_open = [row.evidence_code for row in critical if row.status != "VERIFIED"]
    status = "NOT_READY"
    if any(row.status in {"BLOCKED", "REJECTED"} for row in critical):
        status = "BLOCKED"
    elif any(row.status == "UNDER_REVIEW" for row in requirements):
        status = "UNDER_REVIEW"
    elif any(row.status in {"REQUESTED", "IN_PROGRESS", "SUBMITTED"} for row in requirements):
        status = "EVIDENCE_COLLECTION_IN_PROGRESS"
    elif critical and not critical_open and approvals and all(row.status == "APPROVED" for row in approvals):
        status = "READY_FOR_HUMAN_REVIEW"
    owners: dict[str, int] = {}
    for row in requirements:
        key = "UNASSIGNED" if row.owner_user_id is None else str(row.owner_user_id)
        owners[key] = owners.get(key, 0) + 1
    return {
        "requirements_total": len(requirements),
        "submitted": sum(1 for row in requirements if row.latest_version > 0),
        "verified": sum(1 for row in requirements if row.status == "VERIFIED"),
        "pending_review": sum(1 for row in requirements if row.status in {"SUBMITTED", "UNDER_REVIEW"}),
        "rejected": sum(1 for row in requirements if row.status == "REJECTED"),
        "overdue": len(overdue),
        "blocked": sum(1 for row in requirements if row.status == "BLOCKED"),
        "unassigned": sum(1 for row in requirements if row.assignment_status == "UNASSIGNED"),
        "critical_open": critical_open,
        "approvals_total": len(approvals),
        "approvals_requested": sum(1 for row in approvals if row.status in {"REQUESTED", "PENDING"}),
        "approvals_pending": sum(1 for row in approvals if row.status == "PENDING"),
        "approvals_approved": sum(1 for row in approvals if row.status == "APPROVED"),
        "approvals_rejected": sum(1 for row in approvals if row.status == "REJECTED"),
        "approvals_deferred": sum(1 for row in approvals if row.status == "DEFERRED"),
        "approvals_unassigned": sum(1 for row in approvals if row.status == "NOT_ASSIGNED"),
        "collection_status": status,
        "ready_for_human_review_means_cutover": False,
        "by_owner": [{"owner_id": key, "count": count} for key, count in sorted(owners.items())],
    }


def evidence_view(db: Session, actor: User) -> dict:
    _require_admin(db, actor)
    package = _package(db, actor)
    requirements = list(
        db.scalars(
            select(CutoverEvidenceRequirement)
            .where(CutoverEvidenceRequirement.package_id == package.id)
            .order_by(CutoverEvidenceRequirement.evidence_code)
        ).all()
    )
    submissions = []
    if requirements:
        submissions = list(
            db.scalars(
                select(CutoverEvidenceSubmission)
                .where(CutoverEvidenceSubmission.requirement_id.in_([row.id for row in requirements]))
                .order_by(CutoverEvidenceSubmission.version.asc())
            ).all()
        )
    approvals = list(
        db.scalars(
            select(CutoverApproval)
            .where(CutoverApproval.package_id == package.id)
            .order_by(CutoverApproval.approval_code)
        ).all()
    )
    return {
        "package_id": package.id,
        "revision": package.revision,
        "package_hash": package.package_hash,
        "collection": collection_summary(db, package.id),
        "requirements": requirements,
        "submissions": submissions,
        "approvals": approvals,
        "cutover_execution": "not_available",
    }


def assign_owner(
    db: Session,
    actor: User,
    *,
    code: str,
    user_id: uuid.UUID,
    due_at: datetime | None,
    notes: str | None,
    reviewer_user_id: uuid.UUID | None,
) -> CutoverEvidenceRequirement:
    _require_admin(db, actor)
    package = _package(db, actor)
    row = _requirement(db, package.id, code)
    owner = _user(db, actor, user_id)
    reviewer = _user(db, actor, reviewer_user_id) if reviewer_user_id else None
    if reviewer is not None and not _is_admin(db, reviewer):
        raise HTTPException(status_code=404, detail="The required reviewer must be an active administrator.")
    if reviewer is not None and reviewer.id == owner.id:
        raise HTTPException(status_code=409, detail="The owner cannot be the required reviewer.")
    previous = row.assignment_status
    row.owner_user_id = owner.id
    row.owner_role = get_role_name(db, owner)
    row.assigned_at = datetime.now(UTC)
    row.due_at = due_at
    row.assignment_notes = notes
    row.assignment_status = "ASSIGNED"
    if reviewer is not None:
        row.required_reviewer_user_id = reviewer.id
    action = "owner_reassigned" if previous == "ASSIGNED" else "owner_assigned"
    _audit(db, actor, package, action, row.evidence_code, previous, "ASSIGNED", notes)
    _notify(db, owner.id, "Evidence owner assigned", f"You are the owner for {row.evidence_code}. This is not an approval.")
    db.commit()
    db.refresh(row)
    return row


def request_evidence(db: Session, actor: User, *, code: str, notes: str | None) -> CutoverEvidenceRequirement:
    _require_admin(db, actor)
    package = _package(db, actor)
    row = _requirement(db, package.id, code)
    if row.status in {"VERIFIED", "NOT_APPLICABLE"}:
        raise HTTPException(status_code=409, detail="This requirement is already closed.")
    previous = row.status
    row.status = "REQUESTED"
    if notes:
        row.assignment_notes = notes
    _audit(db, actor, package, "evidence_requested", row.evidence_code, previous, "REQUESTED", notes)
    if row.owner_user_id is not None:
        _notify(db, row.owner_user_id, "Evidence requested", f"{row.evidence_code} was requested. Submission is not verification.")
    _changed(db, actor, package, "An evidence requirement was requested.")
    db.commit()
    db.refresh(row)
    return row


def submit_evidence(
    db: Session,
    actor: User,
    *,
    code: str,
    kind: str,
    description: str,
    reference: str,
    notes: str | None,
) -> CutoverEvidenceSubmission:
    package = _package(db, actor)
    row = _requirement(db, package.id, code)
    if row.owner_user_id is None:
        raise HTTPException(status_code=409, detail="Assign an owner before submitting evidence.")
    if row.owner_user_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the assigned owner can submit this evidence.")
    if kind not in KINDS:
        raise HTTPException(status_code=422, detail="Unsupported evidence type.")
    if len(description.strip()) < 10 or len(reference.strip()) < 3:
        raise HTTPException(status_code=422, detail="A description and a reference are required.")
    version = row.latest_version + 1
    submission = CutoverEvidenceSubmission(
        requirement_id=row.id,
        version=version,
        submitted_by=actor.id,
        evidence_kind=kind,
        description=description.strip(),
        reference=reference.strip(),
        notes=notes,
        package_hash=package.package_hash,
    )
    db.add(submission)
    previous = row.status
    row.latest_version = version
    row.status = "SUBMITTED"
    row.verification_status = "PENDING_REVIEW"
    row.verified_by = None
    row.verified_at = None
    row.verified_version = None
    _audit(db, actor, package, "evidence_submitted", f"{row.evidence_code}#v{version}", previous, "SUBMITTED", description.strip())
    _changed(db, actor, package, "Evidence was submitted and is pending human review.")
    db.commit()
    db.refresh(submission)
    return submission


def review_evidence(
    db: Session,
    actor: User,
    *,
    code: str,
    result: str,
    comment: str | None,
) -> CutoverEvidenceRequirement:
    _require_admin(db, actor)
    package = _package(db, actor)
    row = _requirement(db, package.id, code)
    if result not in {"VERIFIED", "REJECTED", "INSUFFICIENT", "NOT_APPLICABLE"}:
        raise HTTPException(status_code=422, detail="Unsupported verification result.")
    if row.latest_version < 1 and result != "NOT_APPLICABLE":
        raise HTTPException(status_code=409, detail="There is no submitted evidence to review.")
    if row.owner_user_id == actor.id or _submitter(db, row) == actor.id:
        raise HTTPException(status_code=409, detail="The owner or submitter cannot verify their own evidence.")
    if row.required_reviewer_user_id is not None and row.required_reviewer_user_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the designated reviewer can verify this evidence.")
    if result == "NOT_APPLICABLE" and not (comment and len(comment.strip()) >= 10):
        raise HTTPException(status_code=422, detail="Not applicable requires a justification.")
    if result in {"REJECTED", "INSUFFICIENT"} and not (comment and len(comment.strip()) >= 10):
        raise HTTPException(status_code=422, detail="A review comment is required.")
    previous = row.status
    row.verification_comment = comment
    row.verified_by = actor.id
    row.verified_at = datetime.now(UTC)
    row.verified_version = row.latest_version
    if result == "VERIFIED":
        row.status = "VERIFIED"
        row.verification_status = "VERIFIED"
    elif result == "REJECTED":
        row.status = "REJECTED"
        row.verification_status = "REJECTED"
    elif result == "INSUFFICIENT":
        row.status = "IN_PROGRESS"
        row.verification_status = "INSUFFICIENT"
    else:
        if row.critical:
            raise HTTPException(status_code=409, detail="A critical requirement cannot be marked not applicable.")
        row.status = "NOT_APPLICABLE"
        row.verification_status = "INSUFFICIENT"
    action = "evidence_verified" if result == "VERIFIED" else "evidence_rejected" if result == "REJECTED" else "evidence_reviewed"
    _audit(db, actor, package, action, f"{row.evidence_code}#v{row.latest_version}", previous, row.status, comment)
    _changed(db, actor, package, "Evidence verification changed the readiness package.")
    db.commit()
    db.refresh(row)
    return row


def _submitter(db: Session, row: CutoverEvidenceRequirement) -> uuid.UUID | None:
    if row.latest_version < 1:
        return None
    submission = db.scalar(
        select(CutoverEvidenceSubmission).where(
            CutoverEvidenceSubmission.requirement_id == row.id,
            CutoverEvidenceSubmission.version == row.latest_version,
        )
    )
    return None if submission is None else submission.submitted_by


def block_requirement(db: Session, actor: User, *, code: str, reason: str) -> CutoverEvidenceRequirement:
    _require_admin(db, actor)
    if len(reason.strip()) < 10:
        raise HTTPException(status_code=422, detail="A blocker reason is required.")
    package = _package(db, actor)
    row = _requirement(db, package.id, code)
    previous = row.status
    row.status = "BLOCKED"
    row.verification_comment = reason.strip()
    _audit(db, actor, package, "evidence_blocked", row.evidence_code, previous, "BLOCKED", reason.strip())
    _changed(db, actor, package, "An evidence requirement was blocked.")
    db.commit()
    db.refresh(row)
    return row


def assign_approver(
    db: Session,
    actor: User,
    *,
    code: str,
    user_id: uuid.UUID,
    due_at: datetime | None,
) -> CutoverApproval:
    _require_admin(db, actor)
    package = _package(db, actor)
    row = _approval(db, package.id, code)
    if row.status in {"APPROVED", "REJECTED", "DEFERRED"}:
        raise HTTPException(status_code=409, detail="Recorded approval decisions are not reassigned in place.")
    approver = _user(db, actor, user_id)
    previous = row.status
    row.approver_user_id = approver.id
    row.approver_role = get_role_name(db, approver)
    row.assigned_at = datetime.now(UTC)
    row.due_at = due_at
    if row.status == "NOT_ASSIGNED":
        row.status = "NOT_ASSIGNED"
    _audit(db, actor, package, "approver_assigned", row.approval_code, previous, row.status, None)
    _notify(db, approver.id, "Approver assigned", f"You were named for {row.approval_code}. Assignment is not an approval.")
    db.commit()
    db.refresh(row)
    return row


def request_approval(db: Session, actor: User, *, code: str, comment: str | None) -> CutoverApproval:
    _require_admin(db, actor)
    package = _package(db, actor)
    row = _approval(db, package.id, code)
    if row.approver_user_id is None:
        raise HTTPException(status_code=409, detail="Assign an approver before requesting a decision.")
    if row.approver_user_id == actor.id:
        raise HTTPException(status_code=409, detail="The requester cannot be the approver.")
    if row.status in {"APPROVED", "REJECTED", "DEFERRED", "WITHDRAWN"}:
        raise HTTPException(status_code=409, detail="This approval already has a recorded outcome.")
    previous = row.status
    row.status = "PENDING"
    row.requested_by = actor.id
    row.requested_at = datetime.now(UTC)
    row.comments = comment
    _audit(db, actor, package, "approval_requested", row.approval_code, previous, "PENDING", comment)
    _notify(db, row.approver_user_id, "Approval requested", f"{row.approval_code} is waiting for your decision.")
    _changed(db, actor, package, "An approval was requested.")
    db.commit()
    db.refresh(row)
    return row


def decide_approval(
    db: Session,
    actor: User,
    *,
    code: str,
    decision: str,
    comment: str | None,
) -> CutoverApproval:
    if decision not in {"APPROVED", "REJECTED", "DEFERRED", "WITHDRAWN"}:
        raise HTTPException(status_code=422, detail="Unsupported approval decision.")
    if not (comment and len(comment.strip()) >= 10):
        raise HTTPException(status_code=422, detail="An approval comment is required.")
    package = _package(db, actor)
    row = _approval(db, package.id, code)
    if decision == "WITHDRAWN":
        _require_admin(db, actor)
        if row.status != "PENDING" or row.requested_by != actor.id:
            raise HTTPException(status_code=403, detail="Only the requester can withdraw a pending approval.")
    else:
        if row.status != "PENDING":
            raise HTTPException(status_code=409, detail="Request the approval before recording a decision.")
        if row.approver_user_id != actor.id:
            raise HTTPException(status_code=403, detail="Only the assigned approver can record this decision.")
        if row.requested_by == actor.id:
            raise HTTPException(status_code=409, detail="The requester cannot approve their own request.")
        if decision == "APPROVED":
            prior = db.scalar(
                select(CutoverApproval.id).where(
                    CutoverApproval.package_id == package.id,
                    CutoverApproval.status == "APPROVED",
                    CutoverApproval.approver_user_id == actor.id,
                    CutoverApproval.id != row.id,
                )
            )
            if prior is not None:
                raise HTTPException(
                    status_code=409,
                    detail="This person has already approved another category. A different approver is required.",
                )
    previous = row.status
    row.status = decision
    row.decision = decision
    row.decision_at = datetime.now(UTC)
    row.comments = comment.strip()
    row.package_hash = package.package_hash
    if row.related_evidence_code:
        related = db.scalar(
            select(CutoverEvidenceRequirement).where(
                CutoverEvidenceRequirement.package_id == package.id,
                CutoverEvidenceRequirement.evidence_code == row.related_evidence_code,
            )
        )
        row.evidence_version = None if related is None else related.latest_version
    _audit(db, actor, package, "approval_recorded", row.approval_code, previous, decision, comment.strip())
    _changed(db, actor, package, "An approval decision changed the readiness package.")
    db.commit()
    db.refresh(row)
    return row
