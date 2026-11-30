"""Sales contact records, notes, and contact activities."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import (
    SPECIAL_ADD_SALES_CONTACT_NOTE,
    SPECIAL_ASSIGN_SALES_CONTACT_OWNER,
    SPECIAL_BULK_UPDATE_SALES_CONTACTS,
    SPECIAL_CREATE_SALES_CONTACT,
    SPECIAL_CREATE_SALES_CONTACT_ACTIVITY,
    SPECIAL_EDIT_SALES_CONTACT,
    SPECIAL_EDIT_SALES_CONTACT_INFLUENCE,
    SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP,
    SPECIAL_EDIT_SALES_CONTACT_ROLES,
    SPECIAL_VIEW_SALES_CONTACTS,
)
from app.core.exceptions import ProTrackValidationError
from app.core.permissions import user_holds_special
from app.models.models import User
from app.schemas.sales_profile import SalesActivityCreate
from app.services import sales_contact_service as contacts

router = APIRouter(prefix="/sales/contacts", tags=["sales"])


def _require(db: Session, user: User, permission: str) -> None:
    if not user_holds_special(db, user, permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sales access denied")


def _call(func):
    try:
        return func()
    except ProTrackValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/lookups")
def get_lookups(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_CONTACTS)
    return contacts.lookups(db)


@router.get("/summary")
def get_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_CONTACTS)
    return contacts.summary(db)


@router.get("")
def get_contacts(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: str = "",
    sort: str = "name",
    customer_id: str | None = None,
    country: str | None = None,
    owner_user_id: str | None = None,
    owner_scope: str | None = None,
    account_owner_user_id: str | None = None,
    role_id: str | None = None,
    influence: str | None = None,
    relationship: str | None = None,
    follow_up: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_CONTACTS)
    filters = {
        "customer_id": customer_id,
        "country": country,
        "owner_user_id": owner_user_id,
        "owner_scope": owner_scope,
        "account_owner_user_id": account_owner_user_id,
        "role_id": role_id,
        "influence": influence,
        "relationship": relationship,
        "follow_up": follow_up,
    }
    return _call(lambda: contacts.list_contacts(db, page=page, page_size=page_size, search=search, filters=filters, sort=sort))


@router.post("/check-duplicates")
def post_duplicates(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_CREATE_SALES_CONTACT)
    return _call(lambda: {"matches": contacts.check_duplicates(db, payload)})


@router.post("", status_code=status.HTTP_201_CREATED)
def post_contact(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_CREATE_SALES_CONTACT)
    if payload.get("owner_user_id"):
        _require(db, current_user, SPECIAL_ASSIGN_SALES_CONTACT_OWNER)
    if payload.get("role_ids"):
        _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT_ROLES)
    if payload.get("influence_id"):
        _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT_INFLUENCE)
    if payload.get("relationship_status_id"):
        _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP)
    return _call(lambda: contacts.create_contact(db, payload, current_user))


@router.get("/account/{customer_id}")
def get_account_contacts(customer_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_CONTACTS)
    return _call(lambda: contacts.account_contacts(db, customer_id))


@router.post("/bulk")
def post_bulk(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_BULK_UPDATE_SALES_CONTACTS)
    action = str(payload.get("action") or "")
    if action == "owner":
        _require(db, current_user, SPECIAL_ASSIGN_SALES_CONTACT_OWNER)
    elif action == "relationship":
        _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP)
    return _call(lambda: contacts.bulk_update(db, current_user, payload))


@router.get("/{contact_id}")
def get_contact(contact_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_CONTACTS)
    return _call(lambda: contacts.get_contact(db, contact_id))


@router.patch("/{contact_id}")
def patch_contact(contact_id: UUID, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT)
    if "owner_user_id" in payload:
        _require(db, current_user, SPECIAL_ASSIGN_SALES_CONTACT_OWNER)
    if "role_ids" in payload:
        _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT_ROLES)
    if "influence_id" in payload:
        _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT_INFLUENCE)
    if "relationship_status_id" in payload:
        _require(db, current_user, SPECIAL_EDIT_SALES_CONTACT_RELATIONSHIP)
    return _call(lambda: contacts.update_contact(db, contact_id, payload, current_user))


@router.delete("/{contact_id}")
def delete_contact(contact_id: UUID, current_user: User = Depends(get_current_user)):
    raise HTTPException(status_code=status.HTTP_405_METHOD_NOT_ALLOWED, detail="Contacts are not deleted from this screen")


@router.get("/{contact_id}/notes")
def get_notes(contact_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_CONTACTS)
    return _call(lambda: contacts.list_notes(db, contact_id))


@router.post("/{contact_id}/notes", status_code=status.HTTP_201_CREATED)
def post_note(contact_id: UUID, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_ADD_SALES_CONTACT_NOTE)
    return _call(lambda: contacts.add_note(db, contact_id, payload.get("body"), current_user))


@router.get("/{contact_id}/activities")
def get_activities(contact_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_CONTACTS)
    return _call(lambda: contacts.contact_activities(db, contact_id))


@router.post("/{contact_id}/activities", status_code=status.HTTP_201_CREATED)
def post_activity(contact_id: UUID, payload: SalesActivityCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_CREATE_SALES_CONTACT_ACTIVITY)
    return _call(lambda: contacts.add_contact_activity(db, contact_id, payload.model_dump(), current_user))
