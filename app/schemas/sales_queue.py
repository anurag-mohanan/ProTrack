"""Saved views and bulk account changes."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SalesViewWrite(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    filters: dict[str, str] = Field(default_factory=dict)
    sort: str = ""
    shared: bool = False
    surface: str = "accounts"


class SalesViewUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    description: str | None = None
    filters: dict[str, str] | None = None
    sort: str | None = None
    shared: bool | None = None


class SalesViewRead(BaseModel):
    id: UUID
    name: str
    description: str | None = None
    filters: dict[str, str]
    sort: str = ""
    visibility: str
    owner_user_id: UUID
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SalesPresetRead(BaseModel):
    key: str
    name: str
    filters: dict[str, str]
    sort: str = ""


class SalesViewList(BaseModel):
    presets: list[SalesPresetRead]
    views: list[SalesViewRead]


class SalesBulkRequest(BaseModel):
    action: str
    value: str
    customer_ids: list[UUID] = Field(default_factory=list)
    filters: dict[str, str] | None = None
    sort: str | None = None


class SalesOwnerShare(BaseModel):
    name: str
    count: int


class SalesBulkPreview(BaseModel):
    count: int
    action: str
    new_value: str
    owners: list[SalesOwnerShare]
    replaces_existing: int


class SalesBulkResult(BaseModel):
    id: UUID
    actor_id: UUID
    operation: str
    target_value: str
    selected_count: int
    affected_count: int
    failed_count: int
    status: str
    created_at: datetime | None = None
    batch_name: str | None = None
    allocation_method: str | None = None
