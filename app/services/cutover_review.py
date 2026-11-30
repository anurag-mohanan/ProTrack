"""Cutover review workflow.

The package facts come from the Phase 12 approval package. Opening a review
does not verify evidence and does not record a GO. A GO is refused while any
critical prerequisite still lacks complete evidence.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import get_role_name, normalize_role_name
from app.models.cutover_review import (
    CutoverApproval,
    CutoverEvidenceRequirement,
    CutoverReviewAudit,
    CutoverReviewDecision,
    CutoverReviewItem,
    CutoverReviewPackage,
)
from app.models.models import User

PACKAGE_VERSION = "phase12-2026-11-30"
PACKAGE_REF = "docs/PHASE12_APPROVAL_PACKAGE.md"

# evidence_complete is false for every current prerequisite. Phase 12 left
# each one unapproved, and several have no freeze snapshot, restore drill,
# or named owner. A reviewer cannot mark those VERIFIED.
PREREQUISITES: tuple[dict[str, object], ...] = (
    {"id": "CP-01", "requirement": "Written cutover authorization", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-02", "requirement": "Defined cutover scope", "factual_status": "IN PROGRESS", "critical": True},
    {"id": "CP-03", "requirement": "Single-tenant scope confirmed", "factual_status": "IN PROGRESS", "critical": True},
    {"id": "CP-04", "requirement": "Tenant isolation validation", "factual_status": "IN PROGRESS", "critical": True},
    {"id": "CP-05", "requirement": "Impersonation residual accepted by an authorized person", "factual_status": "IN PROGRESS", "critical": True},
    {"id": "CP-06", "requirement": "Write freeze procedure", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-07", "requirement": "Fresh snapshot under a write freeze", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-08", "requirement": "Snapshot integrity of the freeze copy", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-09", "requirement": "Backup of the cutover database", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-10", "requirement": "Restore validation", "factual_status": "NOT TESTED", "critical": True},
    {"id": "CP-11", "requirement": "Rollback plan", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-12", "requirement": "Application health checks", "factual_status": "NOT STARTED", "critical": False},
    {"id": "CP-13", "requirement": "User access checks against the cutover database", "factual_status": "NOT TESTED", "critical": True},
    {"id": "CP-14", "requirement": "Finance migration status acknowledged", "factual_status": "IN PROGRESS", "critical": True},
    {"id": "CP-15", "requirement": "Ticket migration status acknowledged", "factual_status": "IN PROGRESS", "critical": True},
    {"id": "CP-16", "requirement": "File migration status acknowledged", "factual_status": "IN PROGRESS", "critical": True},
    {"id": "CP-17", "requirement": "Reconciliation procedure for the freeze snapshot", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-18", "requirement": "Monitoring plan", "factual_status": "NOT STARTED", "critical": False},
    {"id": "CP-19", "requirement": "Incident escalation", "factual_status": "NOT STARTED", "critical": True},
    {"id": "CP-20", "requirement": "Named go/no-go decision maker", "factual_status": "NOT STARTED", "critical": True},
)

TRANSITIONS = {
    "ASSIGNED": {"IN_REVIEW"},
    "IN_REVIEW": {"NEEDS_EVIDENCE", "BLOCKED", "READY_FOR_DECISION"},
    "NEEDS_EVIDENCE": {"IN_REVIEW", "BLOCKED"},
    "BLOCKED": {"IN_REVIEW", "NEEDS_EVIDENCE"},
    "READY_FOR_DECISION": {"IN_REVIEW", "BLOCKED"},
}


def package_hash(db: Session | None = None, package_id: uuid.UUID | None = None) -> str:
    """Hash the prerequisite facts plus the current evidence and approval state.

    A decision stores the hash at the time it was recorded. A later evidence
    verification or approval decision changes the hash and marks that decision stale.
    """
    payload: dict[str, object] = {
        "prerequisites": [
            {
                "id": item["id"],
                "factual_status": item["factual_status"],
                "critical": item["critical"],
            }
            for item in PREREQUISITES
        ],
        "evidence": [],
        "approvals": [],
    }
    if db is not None and package_id is not None:
        payload["evidence"] = [
            {
                "code": row.evidence_code,
                "status": row.status,
                "verification": row.verification_status,
                "version": row.latest_version,
            }
            for row in db.scalars(
                select(CutoverEvidenceRequirement)
                .where(CutoverEvidenceRequirement.package_id == package_id)
                .order_by(CutoverEvidenceRequirement.evidence_code)
            ).all()
        ]
        payload["approvals"] = [
            {
                "code": row.approval_code,
                "status": row.status,
                "decision": row.decision,
            }
            for row in db.scalars(
                select(CutoverApproval)
                .where(CutoverApproval.package_id == package_id)
                .order_by(CutoverApproval.approval_code)
            ).all()
        ]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _audit(
    db: Session,
    *,
    actor: User,
    package_id: uuid.UUID | None,
    action: str,
    record_ref: str,
    previous_state: str | None,
    new_state: str | None,
    reason: str | None = None,
) -> None:
    db.add(
        CutoverReviewAudit(
            package_id=package_id,
            actor_id=actor.id,
            action=action,
            record_ref=record_ref,
            previous_state=previous_state,
            new_state=new_state,
            reason=reason,
        )
    )


def _latest(db: Session) -> CutoverReviewPackage | None:
    return db.scalar(
        select(CutoverReviewPackage)
        .where(CutoverReviewPackage.version_label == PACKAGE_VERSION)
        .order_by(CutoverReviewPackage.revision.desc())
        .limit(1)
    )


def _items(db: Session, package_id: uuid.UUID) -> list[CutoverReviewItem]:
    return list(
        db.scalars(
            select(CutoverReviewItem)
            .where(CutoverReviewItem.package_id == package_id)
            .order_by(CutoverReviewItem.prerequisite_id)
        ).all()
    )


def _require_reviewer(package: CutoverReviewPackage, actor: User) -> None:
    if package.reviewer_user_id != actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the assigned reviewer can update this review.",
        )


def _is_admin(db: Session, user: User) -> bool:
    return normalize_role_name(get_role_name(db, user)) == normalize_role_name("Admin")


def ensure_package(db: Session, actor: User) -> CutoverReviewPackage:
    current = _latest(db)
    if current is not None:
        _refresh_stale(db, actor, current)
        return current
    package = CutoverReviewPackage(
        version_label=PACKAGE_VERSION,
        revision=1,
        package_ref=PACKAGE_REF,
        package_hash=package_hash(),
        status="NOT_ASSIGNED",
    )
    db.add(package)
    db.flush()
    for item in PREREQUISITES:
        db.add(
            CutoverReviewItem(
                package_id=package.id,
                prerequisite_id=str(item["id"]),
                requirement=str(item["requirement"]),
                evidence_ref=PACKAGE_REF,
                evidence_type="phase12-record",
                evidence_date="2026-11-30",
                factual_status=str(item["factual_status"]),
                evidence_complete=False,
                critical=bool(item["critical"]),
                review_result="NOT_REVIEWED",
            )
        )
    from app.services.cutover_evidence import seed_register

    seed_register(db, package)
    package.package_hash = package_hash(db, package.id)
    _audit(
        db,
        actor=actor,
        package_id=package.id,
        action="package_opened",
        record_ref=str(package.id),
        previous_state=None,
        new_state="NOT_ASSIGNED",
        reason="Opened the Phase 12 package for human review. No decision was recorded.",
    )
    db.commit()
    db.refresh(package)
    return package


def sync_prerequisite_evidence(db: Session, package_id: uuid.UUID) -> None:
    """A prerequisite is complete only when every linked critical requirement is human-verified."""
    requirements = list(
        db.scalars(
            select(CutoverEvidenceRequirement).where(CutoverEvidenceRequirement.package_id == package_id)
        ).all()
    )
    for item in _items(db, package_id):
        linked = [
            row for row in requirements if row.prerequisite_id == item.prerequisite_id and row.critical
        ]
        item.evidence_complete = bool(linked) and all(row.status == "VERIFIED" for row in linked)


def mark_package_changed(db: Session, actor: User, package: CutoverReviewPackage, *, reason: str) -> None:
    """Store the new package hash and preserve prior decisions as stale."""
    current_hash = package_hash(db, package.id)
    if package.package_hash == current_hash:
        return
    previous = package.package_hash
    package.package_hash = current_hash
    decisions = list(
        db.scalars(
            select(CutoverReviewDecision).where(CutoverReviewDecision.package_id == package.id)
        ).all()
    )
    for decision in decisions:
        if decision.package_hash != current_hash and not decision.stale:
            decision.stale = True
            _audit(
                db,
                actor=actor,
                package_id=package.id,
                action="decision_invalidated",
                record_ref=str(decision.id),
                previous_state=previous,
                new_state="stale",
                reason=reason,
            )


def _refresh_stale(db: Session, actor: User, package: CutoverReviewPackage) -> None:
    current_hash = package_hash(db, package.id)
    decisions = list(
        db.scalars(
            select(CutoverReviewDecision).where(CutoverReviewDecision.package_id == package.id)
        ).all()
    )
    changed = False
    for decision in decisions:
        if decision.package_hash != current_hash and not decision.stale:
            decision.stale = True
            changed = True
            _audit(
                db,
                actor=actor,
                package_id=package.id,
                action="decision_invalidated",
                record_ref=str(decision.id),
                previous_state="current",
                new_state="stale",
                reason="The readiness package hash changed after the decision.",
            )
    if changed:
        db.commit()


def assign_reviewer(
    db: Session,
    actor: User,
    *,
    user_id: uuid.UUID,
    deadline_at: datetime | None,
) -> CutoverReviewPackage:
    package = ensure_package(db, actor)
    if package.status not in {"NOT_ASSIGNED", "ASSIGNED"}:
        raise HTTPException(status_code=409, detail="The reviewer cannot be changed after review has started.")
    target = db.get(User, user_id)
    if (
        target is None
        or not target.is_active
        or target.tenant_id != actor.tenant_id
        or not _is_admin(db, target)
    ):
        raise HTTPException(status_code=404, detail="No active administrator was found for that user.")
    previous = package.status
    package.reviewer_user_id = target.id
    package.assigned_at = datetime.now(UTC)
    package.deadline_at = deadline_at
    package.status = "ASSIGNED"
    _audit(
        db,
        actor=actor,
        package_id=package.id,
        action="reviewer_assigned",
        record_ref=str(target.id),
        previous_state=previous,
        new_state="ASSIGNED",
        reason=None,
    )
    db.commit()
    db.refresh(package)
    return package


def transition(db: Session, actor: User, *, new_status: str) -> CutoverReviewPackage:
    package = ensure_package(db, actor)
    _require_reviewer(package, actor)
    allowed = TRANSITIONS.get(package.status, set())
    if new_status not in allowed:
        raise HTTPException(status_code=409, detail="That review status change is not available.")
    if new_status == "READY_FOR_DECISION":
        incomplete = [
            item.prerequisite_id
            for item in _items(db, package.id)
            if item.critical and item.review_result != "VERIFIED"
        ]
        if incomplete:
            raise HTTPException(
                status_code=409,
                detail="Critical prerequisites are not verified. Ready for decision is unavailable.",
            )
    previous = package.status
    package.status = new_status
    _audit(
        db,
        actor=actor,
        package_id=package.id,
        action="status_changed",
        record_ref=str(package.id),
        previous_state=previous,
        new_state=new_status,
        reason=None,
    )
    db.commit()
    db.refresh(package)
    return package


def review_item(
    db: Session,
    actor: User,
    *,
    prerequisite_id: str,
    result: str,
    comment: str | None,
) -> CutoverReviewItem:
    package = ensure_package(db, actor)
    _require_reviewer(package, actor)
    if package.status not in {"IN_REVIEW", "NEEDS_EVIDENCE", "BLOCKED"}:
        raise HTTPException(status_code=409, detail="Evidence can be reviewed only while the review is open.")
    item = db.scalar(
        select(CutoverReviewItem).where(
            CutoverReviewItem.package_id == package.id,
            CutoverReviewItem.prerequisite_id == prerequisite_id,
        )
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Prerequisite was not found.")
    if result not in {"VERIFIED", "REJECTED", "INSUFFICIENT", "NOT_APPLICABLE"}:
        raise HTTPException(status_code=422, detail="Unsupported review result.")
    if result == "VERIFIED" and not item.evidence_complete:
        raise HTTPException(
            status_code=409,
            detail="This prerequisite does not have complete Phase 12 evidence and cannot be verified.",
        )
    if result == "NOT_APPLICABLE" and not (comment and len(comment.strip()) >= 10):
        raise HTTPException(
            status_code=422,
            detail="Not applicable requires a justification.",
        )
    previous = item.review_result
    item.review_result = result
    item.review_comment = comment
    item.reviewed_by = actor.id
    item.reviewed_at = datetime.now(UTC)
    _audit(
        db,
        actor=actor,
        package_id=package.id,
        action="evidence_reviewed",
        record_ref=item.prerequisite_id,
        previous_state=previous,
        new_state=result,
        reason=comment,
    )
    db.commit()
    db.refresh(item)
    return item


def add_comment(db: Session, actor: User, *, text: str) -> CutoverReviewPackage:
    package = ensure_package(db, actor)
    _require_reviewer(package, actor)
    if len(text.strip()) < 3:
        raise HTTPException(status_code=422, detail="A comment is required.")
    _audit(
        db,
        actor=actor,
        package_id=package.id,
        action="comment",
        record_ref=str(package.id),
        previous_state=package.status,
        new_state=package.status,
        reason=text.strip(),
    )
    db.commit()
    db.refresh(package)
    return package


def record_decision(
    db: Session,
    actor: User,
    *,
    decision: str,
    rationale: str,
    outstanding_risks: str | None,
    conditions: str | None,
    comments: str | None,
) -> CutoverReviewDecision:
    package = ensure_package(db, actor)
    _require_reviewer(package, actor)
    if package.status == "DECISION_RECORDED":
        raise HTTPException(
            status_code=409,
            detail="This revision already has a decision. Open a new revision instead of overwriting it.",
        )
    if package.status not in {"IN_REVIEW", "NEEDS_EVIDENCE", "BLOCKED", "READY_FOR_DECISION"}:
        raise HTTPException(status_code=409, detail="Start the review before recording a decision.")
    if decision not in {"GO", "NO-GO", "DEFERRED", "REJECTED"}:
        raise HTTPException(status_code=422, detail="Unsupported decision.")
    if len(rationale.strip()) < 10:
        raise HTTPException(status_code=422, detail="A decision rationale is required.")
    critical = [item for item in _items(db, package.id) if item.critical]
    unverified = [item.prerequisite_id for item in critical if item.review_result != "VERIFIED"]
    if decision == "GO":
        if package.status != "READY_FOR_DECISION" or unverified:
            raise HTTPException(
                status_code=409,
                detail="GO is unavailable until every critical prerequisite is verified.",
            )
    row = CutoverReviewDecision(
        package_id=package.id,
        decision=decision,
        decision_maker_id=actor.id,
        role_name=get_role_name(db, actor),
        rationale=rationale.strip(),
        outstanding_risks=outstanding_risks,
        conditions=conditions,
        comments=comments,
        package_hash=package.package_hash,
        stale=package.package_hash != package_hash(db, package.id),
    )
    db.add(row)
    previous = package.status
    package.status = "DECISION_RECORDED"
    package.completed_at = datetime.now(UTC)
    db.flush()
    _audit(
        db,
        actor=actor,
        package_id=package.id,
        action="decision_recorded",
        record_ref=str(row.id),
        previous_state=previous,
        new_state=decision,
        reason=rationale.strip(),
    )
    db.commit()
    db.refresh(row)
    return row


def reopen(db: Session, actor: User, *, reason: str) -> CutoverReviewPackage:
    current = ensure_package(db, actor)
    if current.status != "DECISION_RECORDED":
        raise HTTPException(status_code=409, detail="A new revision can be opened after a decision is recorded.")
    if len(reason.strip()) < 10:
        raise HTTPException(status_code=422, detail="A reason for the new revision is required.")
    package = CutoverReviewPackage(
        version_label=PACKAGE_VERSION,
        revision=current.revision + 1,
        package_ref=PACKAGE_REF,
        package_hash=package_hash(),
        status="NOT_ASSIGNED",
    )
    db.add(package)
    db.flush()
    for item in PREREQUISITES:
        db.add(
            CutoverReviewItem(
                package_id=package.id,
                prerequisite_id=str(item["id"]),
                requirement=str(item["requirement"]),
                evidence_ref=PACKAGE_REF,
                evidence_type="phase12-record",
                evidence_date="2026-11-30",
                factual_status=str(item["factual_status"]),
                evidence_complete=False,
                critical=bool(item["critical"]),
                review_result="NOT_REVIEWED",
            )
        )
    from app.services.cutover_evidence import seed_register

    seed_register(db, package)
    package.package_hash = package_hash(db, package.id)
    _audit(
        db,
        actor=actor,
        package_id=package.id,
        action="revision_opened",
        record_ref=str(current.id),
        previous_state=f"revision-{current.revision}",
        new_state=f"revision-{package.revision}",
        reason=reason.strip(),
    )
    db.commit()
    db.refresh(package)
    return package


def snapshot(db: Session, actor: User) -> dict:
    package = ensure_package(db, actor)
    items = _items(db, package.id)
    decisions = list(
        db.scalars(
            select(CutoverReviewDecision)
            .where(CutoverReviewDecision.package_id == package.id)
            .order_by(CutoverReviewDecision.created_at.asc())
        ).all()
    )
    history = list(
        db.scalars(
            select(CutoverReviewDecision)
            .join(CutoverReviewPackage, CutoverReviewPackage.id == CutoverReviewDecision.package_id)
            .where(CutoverReviewPackage.version_label == PACKAGE_VERSION)
            .order_by(CutoverReviewDecision.created_at.asc())
        ).all()
    )
    audits = list(
        db.scalars(
            select(CutoverReviewAudit)
            .where(CutoverReviewAudit.package_id == package.id)
            .order_by(CutoverReviewAudit.created_at.asc())
        ).all()
    )
    critical = [item for item in items if item.critical]
    verified = [item for item in critical if item.review_result == "VERIFIED"]
    reviewed = [item for item in items if item.review_result != "NOT_REVIEWED"]
    reviewer = db.get(User, package.reviewer_user_id) if package.reviewer_user_id else None
    from app.services.cutover_evidence import collection_summary

    summary = collection_summary(db, package.id)
    return {
        "package": package,
        "items": items,
        "decisions": decisions,
        "history": history,
        "audits": audits,
        "reviewer": reviewer,
        "critical_total": len(critical),
        "critical_verified": len(verified),
        "reviewed_count": len(reviewed),
        "go_allowed": False,
        "blockers": [item.prerequisite_id for item in critical if item.review_result != "VERIFIED"],
        "collection": summary,
    }
