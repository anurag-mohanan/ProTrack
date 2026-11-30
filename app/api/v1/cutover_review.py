"""Admin API for the human cutover review. There is no cutover execution route."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.auth_deps import require_roles
from app.api.deps import get_db
from app.models.models import User
from app.services import cutover_review

router = APIRouter(prefix="/cutover-review", tags=["cutover-review"])


class AssignRequest(BaseModel):
    user_id: UUID
    deadline_at: datetime | None = None


class StatusRequest(BaseModel):
    status: str


class EvidenceRequest(BaseModel):
    result: str
    comment: str | None = None


class CommentRequest(BaseModel):
    text: str = Field(min_length=3)


class DecisionRequest(BaseModel):
    decision: str
    rationale: str = Field(min_length=10)
    outstanding_risks: str | None = None
    conditions: str | None = None
    comments: str | None = None


class ReopenRequest(BaseModel):
    reason: str = Field(min_length=10)


def _view(db: Session, actor: User) -> dict:
    data = cutover_review.snapshot(db, actor)
    package = data["package"]
    reviewer = data["reviewer"]
    return {
        "version_label": package.version_label,
        "revision": package.revision,
        "package_ref": package.package_ref,
        "package_hash": package.package_hash,
        "status": package.status,
        "assigned_at": package.assigned_at,
        "deadline_at": package.deadline_at,
        "completed_at": package.completed_at,
        "reviewer": None
        if reviewer is None
        else {
            "id": reviewer.id,
            "name": f"{reviewer.first_name} {reviewer.last_name}",
            "role": "Admin",
        },
        "critical_total": data["critical_total"],
        "critical_verified": data["critical_verified"],
        "reviewed_count": data["reviewed_count"],
        "item_count": len(data["items"]),
        "go_allowed": False,
        "blockers": data["blockers"],
        "cutover_execution": "not_available",
        "collection": data["collection"],
        "items": [
            {
                "prerequisite_id": item.prerequisite_id,
                "requirement": item.requirement,
                "evidence_ref": item.evidence_ref,
                "evidence_type": item.evidence_type,
                "evidence_date": item.evidence_date,
                "factual_status": item.factual_status,
                "evidence_complete": item.evidence_complete,
                "critical": item.critical,
                "review_result": item.review_result,
                "review_comment": item.review_comment,
                "reviewed_by": item.reviewed_by,
                "reviewed_at": item.reviewed_at,
            }
            for item in data["items"]
        ],
        "decisions": [
            {
                "id": row.id,
                "decision": row.decision,
                "decision_maker_id": row.decision_maker_id,
                "role_name": row.role_name,
                "created_at": row.created_at,
                "rationale": row.rationale,
                "outstanding_risks": row.outstanding_risks,
                "conditions": row.conditions,
                "comments": row.comments,
                "package_hash": row.package_hash,
                "stale": row.stale,
                "revision": package.revision,
            }
            for row in data["decisions"]
        ],
        "history": [
            {
                "id": row.id,
                "decision": row.decision,
                "decision_maker_id": row.decision_maker_id,
                "created_at": row.created_at,
                "package_hash": row.package_hash,
                "stale": row.stale,
                "rationale": row.rationale,
            }
            for row in data["history"]
        ],
        "audit": [
            {
                "id": row.id,
                "actor_id": row.actor_id,
                "action": row.action,
                "record_ref": row.record_ref,
                "previous_state": row.previous_state,
                "new_state": row.new_state,
                "reason": row.reason,
                "created_at": row.created_at,
            }
            for row in data["audits"]
        ],
    }


@router.get("")
def get_review(
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    return _view(db, actor)


@router.post("/assign")
def assign_reviewer(
    body: AssignRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_review.assign_reviewer(db, actor, user_id=body.user_id, deadline_at=body.deadline_at)
    return _view(db, actor)


@router.post("/status")
def change_status(
    body: StatusRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_review.transition(db, actor, new_status=body.status)
    return _view(db, actor)


@router.post("/items/{prerequisite_id}")
def review_evidence(
    prerequisite_id: str,
    body: EvidenceRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_review.review_item(
        db,
        actor,
        prerequisite_id=prerequisite_id,
        result=body.result,
        comment=body.comment,
    )
    return _view(db, actor)


@router.post("/comments")
def add_comment(
    body: CommentRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_review.add_comment(db, actor, text=body.text)
    return _view(db, actor)


@router.post("/decision")
def record_decision(
    body: DecisionRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    if body.decision == "GO":
        raise HTTPException(
            status_code=409,
            detail="GO is unavailable. Critical Phase 12 prerequisites are not verified.",
        )
    cutover_review.record_decision(
        db,
        actor,
        decision=body.decision,
        rationale=body.rationale,
        outstanding_risks=body.outstanding_risks,
        conditions=body.conditions,
        comments=body.comments,
    )
    return _view(db, actor)


@router.post("/reopen")
def reopen_review(
    body: ReopenRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("Admin")),
) -> dict:
    cutover_review.reopen(db, actor, reason=body.reason)
    return _view(db, actor)
