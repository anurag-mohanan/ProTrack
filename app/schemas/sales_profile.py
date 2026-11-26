"""Sales profile payloads. Customer id and name stay on the customer record."""

from __future__ import annotations

from datetime import datetime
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


class SalesProfileSummary(BaseModel):
    customer_id: UUID
    has_profile: bool
    account_type_name: str | None = None
    relationship_status_name: str | None = None
    priority_name: str | None = None
    owner_name: str | None = None
    profile_status: str


class SalesProfileSummaryQuery(BaseModel):
    customer_ids: list[UUID] = Field(default_factory=list, max_length=200)


class SalesOwnerCandidate(BaseModel):
    id: UUID
    name: str
