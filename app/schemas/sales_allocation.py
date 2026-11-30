"""Portfolio and allocation plans."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SalesShare(BaseModel):
    name: str
    count: int


class SalesPortfolioOwner(BaseModel):
    user_id: UUID
    name: str
    active: bool
    total: int
    not_reviewed: int
    researching: int
    qualified: int
    high_potential: int
    potential: int
    research_completed: int
    follow_ups_due: int
    overdue_follow_ups: int
    countries: list[SalesShare]
    target_account_count: int | None = None
    target_initial_review: int | None = None


class SalesPortfolio(BaseModel):
    total: int
    assigned: int
    unassigned: int
    follow_ups_due: int
    overdue_follow_ups: int
    by_country: list[SalesShare]
    by_account_type: list[SalesShare]
    by_qualification: list[SalesShare]
    by_potential: list[SalesShare]
    by_research: list[SalesShare]
    owners: list[SalesPortfolioOwner]


class SalesTargetWrite(BaseModel):
    target_account_count: int | None = None
    target_initial_review: int | None = None


class SalesTargetRead(BaseModel):
    user_id: UUID
    name: str
    target_account_count: int | None = None
    target_initial_review: int | None = None


class SalesAllocationAssignment(BaseModel):
    customer_id: UUID
    owner_id: UUID


class SalesAllocationRequest(BaseModel):
    method: str
    batch_name: str = ""
    confirm: bool = False
    criteria_field: str | None = None
    customer_ids: list[UUID] = Field(default_factory=list)
    filters: dict[str, str] | None = None
    exclude_ids: list[UUID] = Field(default_factory=list)
    owner_ids: list[UUID] = Field(default_factory=list)
    assignments: list[SalesAllocationAssignment] = Field(default_factory=list)


class SalesAllocationOwnerPreview(BaseModel):
    user_id: UUID
    name: str
    proposed: int
    current: int
    resulting: int
    target_account_count: int | None = None
    target_initial_review: int | None = None


class SalesAllocationRow(BaseModel):
    customer_id: UUID
    code: str
    name: str
    country: str
    account_type: str
    current_owner: str
    owner_id: UUID
    owner_name: str


class SalesAllocationPreview(BaseModel):
    method: str
    criteria_field: str | None = None
    rule: str
    total: int
    unassigned: int
    already_assigned: int
    reassigned: int
    owners: list[SalesAllocationOwnerPreview]
    by_country: list[SalesShare]
    by_account_type: list[SalesShare]
    assignments: list[SalesAllocationRow]


class SalesAllocationHistory(BaseModel):
    id: UUID
    batch_name: str | None = None
    created_at: datetime | None = None
    actor_id: UUID
    accounts: int
    affected: int
    method: str | None = None
    status: str
    owners: list[str]
    previous_owners: list[str]
