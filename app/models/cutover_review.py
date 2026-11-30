"""Human cutover-review records. These tables do not authorize a cutover."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from app.db.base import (
    Base,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Mapped,
    String,
    Text,
    Uuid,
    mapped_column,
)
from app.models.mixins import TenantMixin, TimestampMixin


class CutoverReviewPackage(Base, TimestampMixin, TenantMixin):
    __tablename__ = "cutover_review_packages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_label: Mapped[str] = mapped_column(String(80), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    package_ref: Mapped[str] = mapped_column(String(240), nullable=False)
    package_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="NOT_ASSIGNED")
    reviewer_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class CutoverReviewItem(Base, TimestampMixin, TenantMixin):
    __tablename__ = "cutover_review_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    package_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("cutover_review_packages.id"), nullable=False, index=True
    )
    prerequisite_id: Mapped[str] = mapped_column(String(20), nullable=False)
    requirement: Mapped[str] = mapped_column(String(240), nullable=False)
    evidence_ref: Mapped[str] = mapped_column(String(240), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(80), nullable=False)
    evidence_date: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    factual_status: Mapped[str] = mapped_column(String(40), nullable=False)
    evidence_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    critical: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    review_result: Mapped[str] = mapped_column(String(40), nullable=False, default="NOT_REVIEWED")
    review_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class CutoverReviewDecision(Base, TimestampMixin, TenantMixin):
    __tablename__ = "cutover_review_decisions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    package_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("cutover_review_packages.id"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    decision_maker_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    role_name: Mapped[str] = mapped_column(String(80), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    outstanding_risks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    package_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    stale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CutoverReviewAudit(Base, TimestampMixin, TenantMixin):
    __tablename__ = "cutover_review_audit"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    package_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    record_ref: Mapped[str] = mapped_column(String(80), nullable=False)
    previous_state: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_state: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class CutoverEvidenceRequirement(Base, TimestampMixin, TenantMixin):
    """A required operational evidence item. Creation does not submit or verify evidence."""

    __tablename__ = "cutover_evidence_requirements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    package_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("cutover_review_packages.id"), nullable=False, index=True
    )
    evidence_code: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    requirement: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    prerequisite_id: Mapped[str] = mapped_column(String(20), nullable=False)
    risk_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    critical: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    owner_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    owner_role: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    due_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    assignment_status: Mapped[str] = mapped_column(String(20), nullable=False, default="UNASSIGNED")
    assignment_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    required_reviewer_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="NOT_REQUESTED")
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING_REVIEW")
    verified_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    latest_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CutoverEvidenceSubmission(Base, TimestampMixin, TenantMixin):
    """One evidence version. Later submissions append a row."""

    __tablename__ = "cutover_evidence_submissions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("cutover_evidence_requirements.id"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    submitted_by: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    evidence_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reference: Mapped[str] = mapped_column(String(500), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    package_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class CutoverApproval(Base, TimestampMixin, TenantMixin):
    """A named approval slot. Assignment does not approve it."""

    __tablename__ = "cutover_approvals"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    package_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("cutover_review_packages.id"), nullable=False, index=True
    )
    approval_code: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    requirement: Mapped[str] = mapped_column(String(240), nullable=False)
    approver_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    approver_role: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="NOT_ASSIGNED")
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    due_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    requested_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    requested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    decision: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    related_evidence_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    related_prerequisite: Mapped[str] = mapped_column(String(20), nullable=False)
    package_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    evidence_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
