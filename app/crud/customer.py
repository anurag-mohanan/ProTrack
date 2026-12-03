"""Customer CRUD with optional name/code search."""

from __future__ import annotations

from typing import Any

import uuid
from datetime import date

from sqlalchemy import Select, exists, func, nullsfirst, or_, select

from app.crud.base import CRUDBase
from app.models.models import Customer
from app.models.sales import (
    CustomerSalesProfile,
    SalesAccountActivity,
    SalesPriority,
    SalesQualificationStatus,
    SalesResearchStatus,
)

_SALES_FILTERS = {
    "search",
    "include_inactive",
    "sales_account_type_id",
    "sales_relationship_status_id",
    "sales_owner_user_id",
    "sales_priority_id",
    "sales_qualification",
    "sales_research",
    "sales_potential",
    "sales_owner_scope",
    "follow_up",
        "sales_sort",
        "list_sort",
    "country",
    "parent_customer_id",
    "import_batch_id",
    "data_quality",
}
from app.schemas.organization import CustomerCreate, CustomerUpdate


class CRUDCustomer(CRUDBase[Customer, CustomerCreate, CustomerUpdate]):
    def _apply_filters(
        self,
        stmt: Select[tuple[Customer]],
        filters: dict[str, Any] | None = None,
    ) -> Select[tuple[Customer]]:
        if not filters:
            return stmt.where(Customer.is_active.is_(True))
        include_inactive = bool(filters.get("include_inactive"))
        if "is_active" in filters:
            stmt = stmt.where(Customer.is_active.is_(bool(filters.get("is_active"))))
        elif not include_inactive:
            stmt = stmt.where(Customer.is_active.is_(True))
        search = filters.get("search")
        country = filters.get("country")
        parent_customer_id = filters.get("parent_customer_id")
        import_batch_id = filters.get("import_batch_id")
        data_quality = filters.get("data_quality")
        sales_account_type_id = filters.get("sales_account_type_id")
        sales_relationship_status_id = filters.get("sales_relationship_status_id")
        sales_owner_user_id = filters.get("sales_owner_user_id")
        sales_priority_id = filters.get("sales_priority_id")
        sales_qualification = filters.get("sales_qualification")
        sales_research = filters.get("sales_research")
        sales_potential = filters.get("sales_potential")
        sales_owner_scope = filters.get("sales_owner_scope")
        follow_up = filters.get("follow_up")
        sales_sort = filters.get("list_sort") or filters.get("sales_sort")
        remaining = {
            k: v
            for k, v in filters.items()
            if k not in _SALES_FILTERS and v is not None
        }
        for field, value in remaining.items():
            if hasattr(self.model, field):
                stmt = stmt.where(getattr(self.model, field) == value)
        if isinstance(search, str) and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Customer.name.ilike(term),
                    Customer.code.ilike(term),
                    Customer.website.ilike(term),
                    Customer.city.ilike(term),
                    Customer.state.ilike(term),
                    Customer.country.ilike(term),
                )
            )
        if isinstance(country, str) and country.strip():
            stmt = stmt.where(Customer.country == country.strip())
        if parent_customer_id is not None:
            stmt = stmt.where(Customer.parent_customer_id == parent_customer_id)
        if import_batch_id is not None:
            from app.models.sales_import import SalesImportOutcome

            stmt = stmt.where(
                Customer.code.in_(
                    select(SalesImportOutcome.account_id).where(
                        SalesImportOutcome.batch_id == import_batch_id,
                        SalesImportOutcome.outcome == "INSERTED",
                    )
                )
            )
        if data_quality == "open_exception":
            from app.models.sales_import import SalesImportException

            stmt = stmt.where(
                Customer.code.in_(
                    select(SalesImportException.source_account_id).where(
                        SalesImportException.resolution_status != "RESOLVED"
                    )
                )
            )
        sales_clauses = []
        needs_profile = any(
            value is not None and value != ""
            for value in (
                sales_account_type_id,
                sales_relationship_status_id,
                sales_owner_user_id,
                sales_priority_id,
                sales_qualification,
                sales_research,
                sales_potential,
                sales_owner_scope,
                sales_sort,
            )
        )
        if sales_account_type_id is not None:
            sales_clauses.append(CustomerSalesProfile.account_type_id == sales_account_type_id)
        if sales_relationship_status_id is not None:
            sales_clauses.append(
                CustomerSalesProfile.relationship_status_id == sales_relationship_status_id
            )
        if sales_owner_user_id is not None:
            sales_clauses.append(CustomerSalesProfile.owner_user_id == sales_owner_user_id)
        if sales_priority_id is not None:
            sales_clauses.append(CustomerSalesProfile.priority_id == sales_priority_id)
        if sales_owner_scope == "unassigned":
            sales_clauses.append(
                or_(
                    CustomerSalesProfile.customer_id.is_(None),
                    CustomerSalesProfile.owner_user_id.is_(None),
                )
            )
        elif sales_owner_scope == "assigned":
            sales_clauses.append(CustomerSalesProfile.owner_user_id.is_not(None))
        elif sales_owner_scope == "inactive_owner":
            from app.models.models import User

            sales_clauses.append(
                CustomerSalesProfile.owner_user_id.in_(
                    select(User.id).where(User.is_active.is_(False))
                )
            )
        if sales_qualification:
            sales_clauses.append(_status_clause(db_model=SalesQualificationStatus, column=CustomerSalesProfile.qualification_status_id, value=str(sales_qualification), blank="unreviewed", blank_code="not_reviewed"))
        if sales_research:
            sales_clauses.append(_status_clause(db_model=SalesResearchStatus, column=CustomerSalesProfile.research_status_id, value=str(sales_research), blank="not_started", blank_code="not_started"))
        if sales_potential:
            sales_clauses.append(_status_clause(db_model=SalesPriority, column=CustomerSalesProfile.priority_id, value=str(sales_potential), blank="not_assessed", blank_code="not_assessed"))
        if needs_profile:
            stmt = stmt.outerjoin(
                CustomerSalesProfile,
                CustomerSalesProfile.customer_id == Customer.id,
            )
            if sales_clauses:
                stmt = stmt.where(*sales_clauses)
        if follow_up in {"overdue", "today", "upcoming"}:
            today = date.today()
            when = SalesAccountActivity.follow_up_on < today
            if follow_up == "today":
                when = SalesAccountActivity.follow_up_on == today
            elif follow_up == "upcoming":
                when = SalesAccountActivity.follow_up_on > today
            stmt = stmt.where(
                exists(
                    select(SalesAccountActivity.id).where(
                        SalesAccountActivity.customer_id == Customer.id,
                        SalesAccountActivity.completed_at.is_(None),
                        SalesAccountActivity.follow_up_on.is_not(None),
                        when,
                    )
                )
            )
        if sales_sort:
            stmt = _apply_sort(stmt, str(sales_sort), needs_profile)
        return stmt

    def get_multi(self, db, *, skip: int = 0, limit: int = 100, filters=None, sort: str | None = None):
        merged = dict(filters or {})
        if sort:
            merged["list_sort"] = sort
        stmt = self._apply_filters(select(self.model), merged)
        if not (merged.get("list_sort") or merged.get("sales_sort")):
            stmt = stmt.order_by(Customer.name.asc(), Customer.id.asc())
        return list(db.scalars(stmt.offset(skip).limit(limit)).all())

    def count_multi(
        self,
        db,
        *,
        filters: dict[str, Any] | None = None,
    ) -> int:
        stmt = select(func.count(func.distinct(Customer.id))).select_from(self.model)
        stmt = self._apply_filters(stmt, filters).order_by(None)
        return int(db.scalar(stmt) or 0)


def _directed(column, descending: bool):
    return column.desc() if descending else column.asc()


def _apply_sort(stmt, raw: str, profile_joined: bool):
    descending = raw.startswith("-")
    key = raw[1:] if descending else raw
    if not profile_joined and key in {"qualification", "potential", "owner", "research", "account_type"}:
        stmt = stmt.outerjoin(CustomerSalesProfile, CustomerSalesProfile.customer_id == Customer.id)
    if key in {"name", "code", "country", "city", "created_at", "is_active"}:
        return stmt.order_by(_directed(getattr(Customer, key), descending), Customer.id.asc())
    if key == "qualification":
        return stmt.outerjoin(
            SalesQualificationStatus,
            SalesQualificationStatus.id == CustomerSalesProfile.qualification_status_id,
        ).order_by(nullsfirst(_directed(SalesQualificationStatus.sort_order, descending)), Customer.id.asc())
    if key == "potential":
        return stmt.outerjoin(
            SalesPriority,
            SalesPriority.id == CustomerSalesProfile.priority_id,
        ).order_by(nullsfirst(_directed(SalesPriority.sort_order, descending)), Customer.id.asc())
    if key == "research":
        return stmt.outerjoin(
            SalesResearchStatus,
            SalesResearchStatus.id == CustomerSalesProfile.research_status_id,
        ).order_by(nullsfirst(_directed(SalesResearchStatus.sort_order, descending)), Customer.id.asc())
    if key == "account_type":
        from app.models.sales import SalesAccountType

        return stmt.outerjoin(
            SalesAccountType,
            SalesAccountType.id == CustomerSalesProfile.account_type_id,
        ).order_by(nullsfirst(_directed(SalesAccountType.name, descending)), Customer.id.asc())
    if key == "owner":
        return stmt.order_by(nullsfirst(_directed(CustomerSalesProfile.owner_user_id, descending)), Customer.id.asc())
    if key in {"follow_up", "last_activity"}:
        column = func.min(SalesAccountActivity.follow_up_on) if key == "follow_up" else func.max(SalesAccountActivity.activity_on)
        conditions = [SalesAccountActivity.customer_id == Customer.id]
        if key == "follow_up":
            conditions.extend([
                SalesAccountActivity.completed_at.is_(None),
                SalesAccountActivity.follow_up_on.is_not(None),
            ])
        marker = select(column).where(*conditions).correlate(Customer).scalar_subquery()
        return stmt.order_by(nullsfirst(_directed(marker, descending)), Customer.id.asc())
    return stmt.order_by(Customer.name.asc(), Customer.id.asc())


def _status_clause(*, db_model, column, value: str, blank: str, blank_code: str):
    if value == blank:
        named = select(db_model.id).where(db_model.code == blank_code)
        return or_(column.is_(None), column.in_(named))
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        return column.in_(select(db_model.id).where(db_model.code == value))
    return column == parsed


customer = CRUDCustomer(Customer)
