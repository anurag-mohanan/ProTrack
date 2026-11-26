"""Customer CRUD with optional name/code search."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Select, func, or_, select

from app.crud.base import CRUDBase
from app.models.models import Customer
from app.models.sales import CustomerSalesProfile
from app.schemas.organization import CustomerCreate, CustomerUpdate


class CRUDCustomer(CRUDBase[Customer, CustomerCreate, CustomerUpdate]):
    def _apply_filters(
        self,
        stmt: Select[tuple[Customer]],
        filters: dict[str, Any] | None = None,
    ) -> Select[tuple[Customer]]:
        if not filters:
            return stmt
        search = filters.get("search")
        sales_account_type_id = filters.get("sales_account_type_id")
        sales_relationship_status_id = filters.get("sales_relationship_status_id")
        sales_owner_user_id = filters.get("sales_owner_user_id")
        sales_priority_id = filters.get("sales_priority_id")
        remaining = {
            k: v
            for k, v in filters.items()
            if k
            not in {
                "search",
                "sales_account_type_id",
                "sales_relationship_status_id",
                "sales_owner_user_id",
                "sales_priority_id",
            }
            and v is not None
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
                )
            )
        sales_clauses = []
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
        if sales_clauses:
            stmt = stmt.join(
                CustomerSalesProfile,
                CustomerSalesProfile.customer_id == Customer.id,
            ).where(*sales_clauses)
        return stmt

    def count_multi(
        self,
        db,
        *,
        filters: dict[str, Any] | None = None,
    ) -> int:
        stmt = select(func.count(func.distinct(Customer.id))).select_from(self.model)
        stmt = self._apply_filters(stmt, filters)
        return int(db.scalar(stmt) or 0)


customer = CRUDCustomer(Customer)
