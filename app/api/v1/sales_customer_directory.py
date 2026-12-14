"""Sales customer directory. Uses the canonical customer master."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import (
    SPECIAL_ADD_SALES_NOTE,
    SPECIAL_ASSIGN_SALES_OWNER,
    SPECIAL_EDIT_SALES_PROFILE,
    SPECIAL_MANAGE_CUSTOMERS,
    SPECIAL_VIEW_SALES_PROFILE,
)
from app.core.exceptions import ProTrackValidationError
from app.core.permissions import user_holds_special
from app.models.models import User
from app.services import sales_customer_directory_service as directory

router = APIRouter(prefix="/sales/customers", tags=["sales"])


class CustomerWrite(BaseModel):
    name: str
    website: str | None = None
    linkedin_url: str | None = None
    address: str | None = None
    country: str | None = None
    state: str | None = None
    city: str | None = None
    industry: str | None = None
    notes: str | None = None
    customer_since: date | None = None
    owner_user_id: UUID | None = None
    contact_name: str | None = None
    contact_title: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    contact_linkedin: str | None = None


class CustomerUpdate(BaseModel):
    name: str | None = None
    website: str | None = None
    linkedin_url: str | None = None
    address: str | None = None
    country: str | None = None
    state: str | None = None
    city: str | None = None
    industry: str | None = None
    notes: str | None = None
    customer_since: date | None = None
    is_active: bool | None = None
    owner_user_id: UUID | None = None


class ContactWrite(BaseModel):
    name: str
    job_title: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    is_primary: bool = False


class ContactUpdate(BaseModel):
    name: str | None = None
    job_title: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    is_primary: bool | None = None


class NoteWrite(BaseModel):
    body: str


def _require(db: Session, user: User, permission: str) -> None:
    if not user_holds_special(db, user, permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Customer access denied")


def _run(action):
    try:
        return action()
    except ProTrackValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("")
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    sort: str = "name",
    search: str | None = None,
    status: str = "active",
    country: str | None = None,
    state: str | None = None,
    owner_user_id: str | None = None,
    since_from: str | None = None,
    since_to: str | None = None,
    missing_website: bool = False,
    missing_linkedin: bool = False,
    missing_primary_contact: bool = False,
    activity: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    filters = {
        "search": search, "status": status, "country": country, "state": state,
        "owner_user_id": owner_user_id, "since_from": since_from, "since_to": since_to,
        "missing_website": missing_website, "missing_linkedin": missing_linkedin,
        "missing_primary_contact": missing_primary_contact, "activity": activity,
    }
    return _run(lambda: directory.list_directory(db, page=page, page_size=page_size, sort=sort, filters=filters))


@router.get("/owners")
def list_owners(
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    return directory.search_owners(db, search=search)


@router.get("/{customer_id}")
def get_customer(customer_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    return _run(lambda: directory.get_customer(db, customer_id))


@router.post("", status_code=status.HTTP_201_CREATED)
def post_customer(payload: CustomerWrite, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_MANAGE_CUSTOMERS)
    if payload.owner_user_id and payload.owner_user_id != current_user.id:
        _require(db, current_user, SPECIAL_ASSIGN_SALES_OWNER)
    return _run(lambda: directory.create_customer(db, current_user, payload.model_dump()))


@router.patch("/{customer_id}")
def patch_customer(customer_id: UUID, payload: CustomerUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    changes = payload.model_dump(exclude_unset=True)
    if "owner_user_id" in changes:
        _require(db, current_user, SPECIAL_ASSIGN_SALES_OWNER)
    else:
        _require(db, current_user, SPECIAL_MANAGE_CUSTOMERS)
    if set(changes) - {"owner_user_id"} and not user_holds_special(db, current_user, SPECIAL_MANAGE_CUSTOMERS):
        if not user_holds_special(db, current_user, SPECIAL_EDIT_SALES_PROFILE):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Customer access denied")
    return _run(lambda: directory.update_customer(db, current_user, customer_id, changes))


@router.post("/{customer_id}/contacts", status_code=status.HTTP_201_CREATED)
def post_contact(customer_id: UUID, payload: ContactWrite, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_MANAGE_CUSTOMERS)
    return _run(lambda: directory.add_contact(db, customer_id, payload.model_dump()))


@router.patch("/{customer_id}/contacts/{contact_id}")
def patch_contact(customer_id: UUID, contact_id: UUID, payload: ContactUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_MANAGE_CUSTOMERS)
    return _run(lambda: directory.update_contact(db, customer_id, contact_id, payload.model_dump(exclude_unset=True)))


@router.post("/{customer_id}/contacts/{contact_id}/deactivate")
def deactivate_contact(customer_id: UUID, contact_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_MANAGE_CUSTOMERS)
    return _run(lambda: directory.deactivate_contact(db, customer_id, contact_id))


@router.post("/{customer_id}/notes", status_code=status.HTTP_201_CREATED)
def post_note(customer_id: UUID, payload: NoteWrite, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_ADD_SALES_NOTE)
    return _run(lambda: directory.add_note(db, current_user, customer_id, payload.body))
