"""Evidence collection and named approvals. There is no cutover execution route."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user, require_roles
from app.api.deps import get_db
from app.models.cutover_review import CutoverApproval, CutoverEvidenceRequirement, CutoverEvidenceSubmission
from app.models.models import User
from app.services import cutover_evidence

router = APIRouter(prefix="/cutover-review", tags=["cutover-review"])


class OwnerRequest(BaseModel):
    user_id: UUID
    due_at: datetime | None = None
    notes: str | None = None
    reviewer_user_id: UUID | None = None


class RequestNotes(BaseModel):
    notes: str | None = None


class SubmissionRequest(BaseModel):
    kind: str
    description: str = Field(min_length=10)
    reference: str = Field(min_length=3)
    notes: str | None = None


class VerificationRequest(BaseModel):
    result: str
    comment: str | None = None


class BlockRequest(BaseModel):
    reason: str = Field(min_length=10)


class ApproverRequest(BaseModel):
    user_id: UUID
    due_at: datetime | None = None


class ApprovalRequestBody(BaseModel):
    comment: str | None = None


class ApprovalDecisionBody(BaseModel):
    decision: str
    comment: str = Field(min_length=10)


def _requirement(row: CutoverEvidenceRequirement) -> dict:
    return {
        "id": row.id,
        "evidence_code": row.evidence_code,
        "category": row.category,
        "requirement": row.requirement,
        "description": row.description,
        "prerequisite_id": row.prerequisite_id,
        "risk_id": row.risk_id,
        "critical": row.critical,
        "owner_user_id": row.owner_user_id,
        "owner_role": row.owner_role,
        "assigned_at": row.assigned_at,
        "due_at": row.due_at,
        "assignment_status": row.assignment_status,
        "assignment_notes": row.assignment_notes,
        "required_reviewer_user_id": row.required_reviewer_user_id,
        "status": row.status,
        "verification_status": row.verification_status,
        "verified_by": row.verified_by,
        "verified_at": row.verified_at,
        "verification_comment": row.verification_comment,
        "verified_version": row.verified_version,
        "latest_version": row.latest_version,
        "updated_at": row.updated_at,
    }


def _submission(row: CutoverEvidenceSubmission) -> dict:
    return {
        "id": row.id,
        "requirement_id": row.requirement_id,
        "version": row.version,
        "submitted_by": row.submitted_by,
        "evidence_kind": row.evidence_kind,
        "description": row.description,
        "reference": row.reference,
        "notes": row.notes,
        "created_at": row.created_at,
    }


def _approval(row: CutoverApproval) -> dict:
    return {
        "id": row.id,
        "approval_code": row.approval_code,
        "category": row.category,
        "requirement": row.requirement,
        "approver_user_id": row.approver_user_id,
        "approver_role": row.approver_role,
        "status": row.status,
        "assigned_at": row.assigned_at,
        "due_at": row.due_at,
        "requested_by": row.requested_by,
        "decision_at": row.decision_at,
        "decision": row.decision,
        "comments": row.comments,
        "related_evidence_code": row.related_evidence_code,
        "related_prerequisite": row.related_prerequisite,
        "package_hash": row.package_hash,
        "evidence_version": row.evidence_version,
    }


def _payload(view: dict) -> dict:
    return {
        "package_id": view["package_id"],
        "revision": view["revision"],
        "package_hash": view["package_hash"],
        "collection": view["collection"],
        "requirements": [_requirement(row) for row in view["requirements"]],
        "submissions": [_submission(row) for row in view["submissions"]],
        "approvals": [_approval(row) for row in view["approvals"]],
        "cutover_execution": "not_available",
    }


@router.get("/evidence")
def get_evidence(
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    return _payload(cutover_evidence.evidence_view(db, actor))


@router.post("/evidence/{code}/assign")
def assign_owner(
    code: str,
    body: OwnerRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_evidence.assign_owner(
        db,
        actor,
        code=code,
        user_id=body.user_id,
        due_at=body.due_at,
        notes=body.notes,
        reviewer_user_id=body.reviewer_user_id,
    )
    return _payload(cutover_evidence.evidence_view(db, actor))


@router.post("/evidence/{code}/request")
def request_evidence(
    code: str,
    body: RequestNotes,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_evidence.request_evidence(db, actor, code=code, notes=body.notes)
    return _payload(cutover_evidence.evidence_view(db, actor))


@router.post("/evidence/{code}/submit")
def submit_evidence(
    code: str,
    body: SubmissionRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    cutover_evidence.submit_evidence(
        db,
        actor,
        code=code,
        kind=body.kind,
        description=body.description,
        reference=body.reference,
        notes=body.notes,
    )
    if cutover_evidence._is_admin(db, actor):
        return _payload(cutover_evidence.evidence_view(db, actor))
    return {"recorded": code, "cutover_execution": "not_available"}


@router.post("/evidence/{code}/review")
def review_evidence(
    code: str,
    body: VerificationRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_evidence.review_evidence(db, actor, code=code, result=body.result, comment=body.comment)
    return _payload(cutover_evidence.evidence_view(db, actor))


@router.post("/evidence/{code}/block")
def block_evidence(
    code: str,
    body: BlockRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_evidence.block_requirement(db, actor, code=code, reason=body.reason)
    return _payload(cutover_evidence.evidence_view(db, actor))


@router.post("/approvals/{code}/assign")
def assign_approver(
    code: str,
    body: ApproverRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_evidence.assign_approver(db, actor, code=code, user_id=body.user_id, due_at=body.due_at)
    return _payload(cutover_evidence.evidence_view(db, actor))


@router.post("/approvals/{code}/request")
def request_approval(
    code: str,
    body: ApprovalRequestBody,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_evidence.request_approval(db, actor, code=code, comment=body.comment)
    return _payload(cutover_evidence.evidence_view(db, actor))


@router.post("/approvals/{code}/decide")
def decide_approval(
    code: str,
    body: ApprovalDecisionBody,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    cutover_evidence.decide_approval(db, actor, code=code, decision=body.decision, comment=body.comment)
    if cutover_evidence._is_admin(db, actor):
        return _payload(cutover_evidence.evidence_view(db, actor))
    return {"recorded": code, "decision": body.decision, "cutover_execution": "not_available"}
