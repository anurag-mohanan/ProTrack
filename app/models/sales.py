"""Sales profile on the existing customer master. Phase B.

``customer_id`` is the primary key. There is no second commercial account id.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TenantMixin, TimestampMixin


class SalesLookup(Base, TimestampMixin, TenantMixin):
    """Shared columns for configurable sales classifications."""

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class SalesAccountType(SalesLookup):
    __tablename__ = "sales_account_types"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_sales_account_types_tenant_code"),
    )


class SalesRelationshipStatus(SalesLookup):
    __tablename__ = "sales_relationship_statuses"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "code", name="uq_sales_relationship_statuses_tenant_code"
        ),
    )


class SalesPriority(SalesLookup):
    __tablename__ = "sales_priorities"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_sales_priorities_tenant_code"),
    )


class SalesQualificationStatus(SalesLookup):
    """Configurable sales qualification. A blank value means Not Reviewed."""

    __tablename__ = "sales_qualification_statuses"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_sales_qualification_statuses_tenant_code"),
    )


class SalesResearchStatus(SalesLookup):
    """Configurable research progress. A blank value means Not Started."""

    __tablename__ = "sales_research_statuses"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_sales_research_statuses_tenant_code"),
    )


class CustomerSalesProfile(Base, TimestampMixin, TenantMixin):
    """One sales profile per existing customer. Absent until someone creates it."""

    __tablename__ = "customer_sales_profiles"

    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        primary_key=True,
    )
    account_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_account_types.id"), nullable=True
    )
    relationship_status_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_relationship_statuses.id"), nullable=True
    )
    priority_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_priorities.id"), nullable=True
    )
    owner_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)
    qualification_status_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_qualification_statuses.id"), nullable=True
    )
    research_status_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_research_statuses.id"), nullable=True
    )
    target_market: Mapped[Optional[str]] = mapped_column(String(200))
    capabilities: Mapped[Optional[str]] = mapped_column(Text)
    areas_of_interest: Mapped[Optional[str]] = mapped_column(Text)
    competitor_notes: Mapped[Optional[str]] = mapped_column(Text)
    last_researched_on: Mapped[Optional[date]] = mapped_column(Date)
    next_review_on: Mapped[Optional[date]] = mapped_column(Date)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    updated_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    customer = relationship("Customer", back_populates="sales_profile")
    account_type = relationship("SalesAccountType")
    relationship_status = relationship("SalesRelationshipStatus")
    priority = relationship("SalesPriority")
    qualification_status = relationship("SalesQualificationStatus")
    research_status = relationship("SalesResearchStatus")
    owner = relationship("User", foreign_keys=[owner_user_id])


class SalesAccountNote(Base, TimestampMixin, TenantMixin):
    """Dated account note. New notes do not replace earlier ones."""

    __tablename__ = "sales_account_notes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    author = relationship("User")


class SalesAccountActivity(Base, TimestampMixin, TenantMixin):
    """A recorded sales activity and an optional follow-up date."""

    __tablename__ = "sales_account_activities"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    activity_on: Mapped[date] = mapped_column(Date, nullable=False)
    owner_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    follow_up_on: Mapped[Optional[date]] = mapped_column(Date)
    outcome: Mapped[Optional[str]] = mapped_column(String(200))
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="normal", server_default="normal")
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    contact_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_contacts.id"), nullable=True, index=True
    )
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    owner = relationship("User", foreign_keys=[owner_user_id])


class SalesSavedView(Base, TimestampMixin, TenantMixin):
    """A named account-list filter. Built-in queues are not stored here."""

    __tablename__ = "sales_saved_views"
    __table_args__ = (
        UniqueConstraint("tenant_id", "owner_user_id", "name", name="uq_sales_saved_views_owner_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    filters_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    sort: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    visibility: Mapped[str] = mapped_column(String(20), nullable=False, default="personal")
    surface: Mapped[str] = mapped_column(String(20), nullable=False, default="accounts", server_default="accounts")
    owner_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)


class SalesBulkOperation(Base, TimestampMixin, TenantMixin):
    """One confirmed bulk change. This record is not edited after it is written."""

    __tablename__ = "sales_bulk_operations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    operation: Mapped[str] = mapped_column(String(40), nullable=False)
    target_value: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    selected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    affected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="COMPLETED")
    batch_name: Mapped[Optional[str]] = mapped_column(String(120))
    allocation_method: Mapped[Optional[str]] = mapped_column(String(40))


class SalesBulkOperationItem(Base, TimestampMixin, TenantMixin):
    """Previous and new value for one account in a bulk change."""

    __tablename__ = "sales_bulk_operation_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    operation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_bulk_operations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    account_code: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    previous_value: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    new_value: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    outcome: Mapped[str] = mapped_column(String(20), nullable=False, default="UPDATED")
    contact_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)


class SalesOwnerAllocationTarget(Base, TimestampMixin, TenantMixin):
    """Optional planning target for one employee. Unset means no target."""

    __tablename__ = "sales_owner_allocation_targets"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), primary_key=True
    )
    target_account_count: Mapped[Optional[int]] = mapped_column(Integer)
    target_initial_review: Mapped[Optional[int]] = mapped_column(Integer)
    updated_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class SalesContactLookup(Base, TimestampMixin, TenantMixin):
    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class SalesContactRole(SalesContactLookup):
    __tablename__ = "sales_contact_roles"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_sales_contact_roles_tenant_code"),)


class SalesContactInfluence(SalesContactLookup):
    __tablename__ = "sales_contact_influences"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_sales_contact_influences_tenant_code"),)


class SalesContactRelationship(SalesContactLookup):
    __tablename__ = "sales_contact_relationships"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_sales_contact_relationships_tenant_code"),)


class SalesContact(Base, TimestampMixin, TenantMixin):
    """A person at an existing account. This is not a ProTrack user."""

    __tablename__ = "sales_contacts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    job_title: Mapped[Optional[str]] = mapped_column(String(150))
    department: Mapped[Optional[str]] = mapped_column(String(150))
    work_email: Mapped[Optional[str]] = mapped_column(String(255))
    alternate_email: Mapped[Optional[str]] = mapped_column(String(255))
    work_phone: Mapped[Optional[str]] = mapped_column(String(50))
    mobile_phone: Mapped[Optional[str]] = mapped_column(String(50))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500))
    other_profile_url: Mapped[Optional[str]] = mapped_column(String(500))
    influence_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_contact_influences.id"), nullable=True
    )
    relationship_status_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_contact_relationships.id"), nullable=True
    )
    owner_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(200))
    country: Mapped[Optional[str]] = mapped_column(String(120))
    preferred_method: Mapped[Optional[str]] = mapped_column(String(40))
    source_type: Mapped[Optional[str]] = mapped_column(String(40))
    source_reference: Mapped[Optional[str]] = mapped_column(String(500))
    verification_status: Mapped[str] = mapped_column(String(30), nullable=False, default="not_verified")
    recorded_on: Mapped[Optional[date]] = mapped_column(Date)
    last_contact_on: Mapped[Optional[date]] = mapped_column(Date)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)
    updated_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True)

    customer = relationship("Customer")
    influence = relationship("SalesContactInfluence")
    relationship_status = relationship("SalesContactRelationship")
    owner = relationship("User", foreign_keys=[owner_user_id])


class SalesContactRoleLink(Base, TenantMixin):
    """A contact can hold more than one role."""

    __tablename__ = "sales_contact_role_links"

    contact_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_contacts.id", ondelete="CASCADE"), primary_key=True
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_contact_roles.id"), primary_key=True
    )
    role = relationship("SalesContactRole")


class SalesContactNote(Base, TimestampMixin, TenantMixin):
    """Dated note for one contact. Account notes stay on the account."""

    __tablename__ = "sales_contact_notes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contact_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sales_contacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True)
    author_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    author = relationship("User")
