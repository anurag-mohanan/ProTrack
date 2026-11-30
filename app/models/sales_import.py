"""Dry-run batches for the sales workbook. These rows are not customers."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TenantMixin, TimestampMixin


class SalesImportBatch(Base, TimestampMixin, TenantMixin):
    __tablename__ = "sales_import_batches"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_filename: Mapped[str] = mapped_column(String(260), nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_version: Mapped[str] = mapped_column(String(40), nullable=False)
    worksheet_name: Mapped[str] = mapped_column(String(120), nullable=False)
    prepared_by_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    mapping_version: Mapped[str] = mapped_column(String(40), nullable=False)
    validation_status: Mapped[str] = mapped_column(String(20), nullable=False)
    dry_run_status: Mapped[str] = mapped_column(String(40), nullable=False)
    import_executed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    warning_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    review_status: Mapped[str] = mapped_column(String(40), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    report_json: Mapped[str] = mapped_column(Text, nullable=False)


class SalesImportRun(Base, TimestampMixin, TenantMixin):
    """Authorization and execution record for one preparation batch."""

    __tablename__ = "sales_import_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_import_batches.id"), nullable=False, unique=True
    )
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    reconciliation_status: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    scope: Mapped[str] = mapped_column(String(40), nullable=False)
    authorized_by_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    mapping_version: Mapped[str] = mapped_column(String(40), nullable=False)
    report_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    expected_inserts: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_reviews: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expected_rejections: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expected_skips: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inserted_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    review_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rollback_result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reconciliation_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    completed_at: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)


class SalesImportOutcome(Base, TimestampMixin, TenantMixin):
    """One source row's result. This is not a customer."""

    __tablename__ = "sales_import_outcomes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_import_runs.id"), nullable=False, index=True
    )
    batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_import_batches.id"), nullable=False, index=True
    )
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)
    account_id: Mapped[str] = mapped_column(String(20), nullable=False)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    outcome: Mapped[str] = mapped_column(String(40), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)


class SalesImportException(Base, TimestampMixin, TenantMixin):
    """A source row held out of the working dataset. This is not a customer."""

    __tablename__ = "sales_import_exceptions"
    __table_args__ = (
        UniqueConstraint("batch_id", "source_account_id", name="uq_sales_import_exception_account"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sales_import_batches.id"), nullable=False)
    outcome_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("sales_import_outcomes.id"), nullable=True)
    source_account_id: Mapped[str] = mapped_column(String(20), nullable=False)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    categories_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    source_filename: Mapped[str] = mapped_column(String(260), nullable=False)
    worksheet_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)
    application_status: Mapped[str] = mapped_column(String(40), nullable=False)
    resolution_status: Mapped[str] = mapped_column(String(20), nullable=False, default="OPEN")
    classification: Mapped[str] = mapped_column(String(40), nullable=False, default="NOT CLASSIFIED")
    readiness_status: Mapped[str] = mapped_column(String(40), nullable=False, default="NOT REVIEWED")
    severity: Mapped[str] = mapped_column(String(10), nullable=False, default="medium")
    owner_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    website: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    domain_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    country: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    state: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    city: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    relationship_status: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    account_type: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    owner_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    detail_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")


class SalesImportExceptionAudit(Base, TimestampMixin, TenantMixin):
    __tablename__ = "sales_import_exception_audits"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    exception_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sales_import_exceptions.id"), nullable=False, index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    old_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class SalesLookupMapping(Base, TimestampMixin, TenantMixin):
    """A reviewer decision about a source value. It does not create a lookup or a user."""

    __tablename__ = "sales_lookup_mappings"
    __table_args__ = (
        UniqueConstraint("batch_id", "category", "source_value", name="uq_sales_lookup_mapping_value"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sales_import_batches.id"), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    source_value: Mapped[str] = mapped_column(String(200), nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    candidates_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    suggested_value: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    confidence: Mapped[str] = mapped_column(String(20), nullable=False, default="none")
    decision: Mapped[str] = mapped_column(String(48), nullable=False, default="REQUIRES REVIEW")
    target_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    reviewer_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approval_status: Mapped[str] = mapped_column(String(20), nullable=False, default="NOT REQUESTED")


class SalesAccountSource(Base, TimestampMixin, TenantMixin):
    """Original workbook values kept when a structured field is left unresolved."""

    __tablename__ = "sales_account_sources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sales_import_batches.id"), nullable=False, index=True)
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=True)
    account_id: Mapped[str] = mapped_column(String(20), nullable=False)
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)
    source_owner: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    owner_status: Mapped[str] = mapped_column(String(20), nullable=False, default="UNASSIGNED")
    source_relationship_status: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    relationship_status_flag: Mapped[str] = mapped_column(String(20), nullable=False, default="UNRESOLVED")
    source_account_type: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    account_type_flag: Mapped[str] = mapped_column(String(20), nullable=False, default="UNRESOLVED")
    source_parent_account_id: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source_parent_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    parent_status: Mapped[str] = mapped_column(String(20), nullable=False, default="NOT_LINKED")
    warnings_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    review_flags: Mapped[str] = mapped_column(Text, nullable=False, default="")


class SalesDataCorrection(Base, TimestampMixin, TenantMixin):
    """A proposed source correction. It does not change a customer or the workbook."""

    __tablename__ = "sales_data_corrections"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    exception_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sales_import_exceptions.id"), nullable=False, index=True)
    field_name: Mapped[str] = mapped_column(String(60), nullable=False)
    original_value: Mapped[str] = mapped_column(Text, nullable=False, default="")
    proposed_value: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    reviewer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    approval_status: Mapped[str] = mapped_column(String(20), nullable=False, default="PROPOSED")
    applied_at: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
