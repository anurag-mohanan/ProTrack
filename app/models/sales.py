"""Sales profile on the existing customer master. Phase B.

``customer_id`` is the primary key. There is no second commercial account id.
"""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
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
    owner = relationship("User", foreign_keys=[owner_user_id])
