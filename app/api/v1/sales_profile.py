"""Sales profile API. Customer identity stays on ``customers.id``."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import (
    SPECIAL_ASSIGN_SALES_OWNER,
    SPECIAL_CHANGE_SALES_ACCOUNT_TYPE,
    SPECIAL_CHANGE_SALES_PRIORITY,
    SPECIAL_CHANGE_SALES_QUALIFICATION,
    SPECIAL_CHANGE_SALES_RELATIONSHIP_STATUS,
    SPECIAL_CHANGE_SALES_RESEARCH,
    SPECIAL_CONFIGURE_SALES_LOOKUPS,
    SPECIAL_CREATE_SALES_PROFILE,
    SPECIAL_EDIT_SALES_INTELLIGENCE,
    SPECIAL_EDIT_SALES_PROFILE,
    SPECIAL_VIEW_SALES_PROFILE,
)
from app.core.exceptions import ProTrackValidationError
from app.core.permissions import is_admin, user_holds_special
from app.models.models import User
from app.schemas.sales_profile import (
    SalesLookupsRead,
    SalesLookupCreate,
    SalesLookupRead,
    SalesLookupUpdate,
    SalesOwnerCandidate,
    SalesProfileState,
    SalesProfileSummary,
    SalesProfileSummaryQuery,
    SalesProfileWrite,
)
from app.services import sales_profile_service as sales

router = APIRouter(prefix="/sales", tags=["sales"])

_FIELD_SPECIAL = {
    "account_type_id": SPECIAL_CHANGE_SALES_ACCOUNT_TYPE,
    "relationship_status_id": SPECIAL_CHANGE_SALES_RELATIONSHIP_STATUS,
    "priority_id": SPECIAL_CHANGE_SALES_PRIORITY,
    "owner_user_id": SPECIAL_ASSIGN_SALES_OWNER,
    "notes": SPECIAL_EDIT_SALES_PROFILE,
    "qualification_status_id": SPECIAL_CHANGE_SALES_QUALIFICATION,
    "research_status_id": SPECIAL_CHANGE_SALES_RESEARCH,
    "target_market": SPECIAL_EDIT_SALES_INTELLIGENCE,
    "capabilities": SPECIAL_EDIT_SALES_INTELLIGENCE,
    "areas_of_interest": SPECIAL_EDIT_SALES_INTELLIGENCE,
    "competitor_notes": SPECIAL_EDIT_SALES_INTELLIGENCE,
    "last_researched_on": SPECIAL_EDIT_SALES_INTELLIGENCE,
    "next_review_on": SPECIAL_EDIT_SALES_INTELLIGENCE,
}


def require_customer_or_sales_reader(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    """Customer master reads: Admin, or a user allowed to view the sales profile."""
    if is_admin(db, current_user) or user_holds_special(
        db, current_user, SPECIAL_VIEW_SALES_PROFILE
    ):
        return current_user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Customer access denied")


def _require(db: Session, user: User, permission: str) -> None:
    if not user_holds_special(db, user, permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sales profile access denied")


def _raise(exc: ProTrackValidationError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


def _check_fields(db: Session, user: User, changes: dict) -> None:
    for field in changes:
        special = _FIELD_SPECIAL.get(field)
        if special is not None:
            _require(db, user, special)


@router.get("/lookups", response_model=SalesLookupsRead)
def get_lookups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    include_inactive: bool = False,
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    rows = sales.list_lookups(db, active_only=not include_inactive)
    db.commit()
    return SalesLookupsRead(
        account_types=rows["account-types"],
        relationship_statuses=rows["relationship-statuses"],
        priorities=rows["priorities"],
        qualification_statuses=rows["qualification-statuses"],
        research_statuses=rows["research-statuses"],
    )


@router.post("/lookups/{kind}", response_model=SalesLookupRead, status_code=status.HTTP_201_CREATED)
def post_lookup(
    kind: str,
    payload: SalesLookupCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_CONFIGURE_SALES_LOOKUPS)
    try:
        return sales.create_lookup(
            db,
            kind,
            name=payload.name,
            code=payload.code,
            description=payload.description,
            sort_order=payload.sort_order,
            user=current_user,
        )
    except ProTrackValidationError as exc:
        _raise(exc)


@router.patch("/lookups/{kind}/{lookup_id}", response_model=SalesLookupRead)
def patch_lookup(
    kind: str,
    lookup_id: UUID,
    payload: SalesLookupUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_CONFIGURE_SALES_LOOKUPS)
    try:
        return sales.update_lookup(
            db, kind, lookup_id, payload.model_dump(exclude_unset=True), current_user
        )
    except ProTrackValidationError as exc:
        _raise(exc)


@router.get("/owner-candidates", response_model=list[SalesOwnerCandidate])
def get_owner_candidates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not (
        user_holds_special(db, current_user, SPECIAL_ASSIGN_SALES_OWNER)
        or user_holds_special(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sales profile access denied")
    return [
        SalesOwnerCandidate(id=user.id, name=f"{user.first_name} {user.last_name}".strip())
        for user in sales.owner_candidates(db)
    ]


@router.post("/profile-summaries", response_model=list[SalesProfileSummary])
def post_summaries(
    payload: SalesProfileSummaryQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    return sales.summaries(db, payload.customer_ids)


@router.get("/profiles/{customer_id}", response_model=SalesProfileState)
def get_profile(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    try:
        customer, profile = sales.get_state(db, customer_id)
    except ProTrackValidationError as exc:
        _raise(exc)
    return sales.profile_payload(customer, profile)


@router.post("/profiles/{customer_id}", response_model=SalesProfileState, status_code=status.HTTP_201_CREATED)
def post_profile(
    customer_id: UUID,
    payload: SalesProfileWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_CREATE_SALES_PROFILE)
    changes = payload.model_dump(exclude_unset=True)
    _check_fields(db, current_user, changes)
    try:
        sales.create_profile(db, customer_id, changes, current_user)
        customer, profile = sales.get_state(db, customer_id)
    except ProTrackValidationError as exc:
        _raise(exc)
    return sales.profile_payload(customer, profile)


@router.patch("/profiles/{customer_id}", response_model=SalesProfileState)
def patch_profile(
    customer_id: UUID,
    payload: SalesProfileWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No sales changes were sent")
    _check_fields(db, current_user, changes)
    try:
        sales.update_profile(db, customer_id, changes, current_user)
        customer, profile = sales.get_state(db, customer_id)
    except ProTrackValidationError as exc:
        _raise(exc)
    return sales.profile_payload(customer, profile)
