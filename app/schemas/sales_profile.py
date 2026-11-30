"""Sales profile payloads. Customer id and name stay on the customer record."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SalesLookupRead(BaseModel):
    id: UUID
    code: str
    name: str
    description: str | None = None
    sort_order: int = 0
    is_active: bool = True

    model_config = {"from_attributes": True}


class SalesLookupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=50)
    description: str | None = None
    sort_order: int | None = None


class SalesLookupUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class SalesLookupsRead(BaseModel):
    account_types: list[SalesLookupRead]
    relationship_statuses: list[SalesLookupRead]
    priorities: list[SalesLookupRead]
    qualification_statuses: list[SalesLookupRead] = []
    research_statuses: list[SalesLookupRead] = []


class SalesProfileRead(BaseModel):
    customer_id: UUID
    account_type_id: UUID | None = None
    account_type_name: str | None = None
    relationship_status_id: UUID | None = None
    relationship_status_name: str | None = None
    priority_id: UUID | None = None
    priority_name: str | None = None
    owner_user_id: UUID | None = None
    owner_name: str | None = None
    notes: str | None = None
    qualification_status_id: UUID | None = None
    qualification_name: str | None = None
    research_status_id: UUID | None = None
    research_name: str | None = None
    potential_name: str | None = None
    target_market: str | None = None
    capabilities: str | None = None
    areas_of_interest: str | None = None
    competitor_notes: str | None = None
    last_researched_on: date | None = None
    next_review_on: date | None = None
    profile_status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SalesProfileState(BaseModel):
    customer_id: UUID
    customer_name: str
    customer_code: str | None = None
    profile: SalesProfileRead | None = None


class SalesProfileWrite(BaseModel):
    account_type_id: UUID | None = None
    relationship_status_id: UUID | None = None
    priority_id: UUID | None = None
    owner_user_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=8000)
    qualification_status_id: UUID | None = None
    research_status_id: UUID | None = None
    target_market: str | None = Field(default=None, max_length=200)
    capabilities: str | None = Field(default=None, max_length=8000)
    areas_of_interest: str | None = Field(default=None, max_length=8000)
    competitor_notes: str | None = Field(default=None, max_length=8000)
    last_researched_on: date | None = None
    next_review_on: date | None = None


class SalesProfileSummary(BaseModel):
    customer_id: UUID
    has_profile: bool
    account_type_name: str | None = None
    relationship_status_name: str | None = None
    priority_name: str | None = None
    owner_name: str | None = None
    qualification_name: str | None = None
    research_name: str | None = None
    potential_name: str | None = None
    last_activity_on: date | None = None
    next_follow_up_on: date | None = None
    profile_status: str


class SalesProfileSummaryQuery(BaseModel):
    customer_ids: list[UUID] = Field(default_factory=list, max_length=200)


class SalesNoteRead(BaseModel):
    id: UUID
    customer_id: UUID
    author_id: UUID
    author_name: str
    body: str
    created_at: datetime | None = None


class SalesNoteCreate(BaseModel):
    body: str = Field(min_length=1, max_length=8000)


class SalesActivityRead(BaseModel):
    id: UUID
    customer_id: UUID
    activity_type: str
    activity_type_label: str
    activity_on: date
    owner_user_id: UUID | None = None
    owner_name: str | None = None
    summary: str
    follow_up_on: date | None = None
    outcome: str | None = None
    priority: str = "normal"
    completed_at: datetime | None = None
    completed_by_id: UUID | None = None
    contact_id: UUID | None = None
    created_at: datetime | None = None


class SalesActivityCreate(BaseModel):
    activity_type: str = Field(min_length=1, max_length=40)
    activity_on: date
    owner_user_id: UUID | None = None
    summary: str = Field(default="", max_length=8000)
    follow_up_on: date | None = None
    outcome: str | None = Field(default=None, max_length=200)
    priority: str | None = Field(default=None, max_length=20)
    contact_id: UUID | None = None


class SalesActivityUpdate(BaseModel):
    activity_type: str | None = Field(default=None, max_length=40)
    activity_on: date | None = None
    owner_user_id: UUID | None = None
    summary: str | None = Field(default=None, max_length=8000)
    follow_up_on: date | None = None
    outcome: str | None = Field(default=None, max_length=200)
    priority: str | None = Field(default=None, max_length=20)
    completed: bool | None = None


class SalesWorkCard(BaseModel):
    key: str
    label: str
    count: int
    filter: dict[str, str]


class SalesOwnerCount(BaseModel):
    user_id: UUID | None = None
    name: str
    count: int
    not_reviewed: int = 0
    researching: int = 0
    qualified: int = 0
    high_potential: int = 0
    follow_ups_due: int = 0


class SalesWorkSummary(BaseModel):
    cards: list[SalesWorkCard]
    owners: list[SalesOwnerCount]


class SalesOwnerCandidate(BaseModel):
    id: UUID
    name: str
