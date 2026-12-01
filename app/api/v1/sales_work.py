"""Sales notes, activities, and work summary."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import (
    SPECIAL_ADD_SALES_NOTE,
    SPECIAL_CREATE_SALES_ACTIVITY,
    SPECIAL_UPDATE_SALES_ACTIVITY,
    SPECIAL_VIEW_SALES_PROFILE,
)
from app.core.exceptions import ProTrackValidationError
from app.core.permissions import user_holds_special
from app.models.models import User
from app.schemas.sales_profile import (
    SalesActivityCreate,
    SalesActivityRead,
    SalesActivityUpdate,
    SalesNoteCreate,
    SalesNoteRead,
    SalesWorkSummary,
)
from app.services import sales_work_service as work

router = APIRouter(prefix="/sales", tags=["sales"])


def _require(db: Session, user: User, permission: str) -> None:
    if not user_holds_special(db, user, permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sales access denied")


def _raise(exc: ProTrackValidationError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/work-summary", response_model=SalesWorkSummary)
def get_work_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    return work.work_summary(db)


@router.get("/profiles/{customer_id}/notes", response_model=list[SalesNoteRead])
def get_notes(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    try:
        return work.list_notes(db, customer_id)
    except ProTrackValidationError as exc:
        _raise(exc)


@router.post("/profiles/{customer_id}/notes", response_model=SalesNoteRead, status_code=status.HTTP_201_CREATED)
def post_note(
    customer_id: UUID,
    payload: SalesNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_ADD_SALES_NOTE)
    try:
        return work.add_note(db, customer_id, payload.body, current_user)
    except ProTrackValidationError as exc:
        _raise(exc)


@router.get("/profiles/{customer_id}/activities", response_model=list[SalesActivityRead])
def get_activities(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    try:
        return work.list_activities(db, customer_id)
    except ProTrackValidationError as exc:
        _raise(exc)


@router.post("/profiles/{customer_id}/activities", response_model=SalesActivityRead, status_code=status.HTTP_201_CREATED)
def post_activity(
    customer_id: UUID,
    payload: SalesActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_CREATE_SALES_ACTIVITY)
    try:
        return work.add_activity(db, customer_id, payload.model_dump(), current_user)
    except ProTrackValidationError as exc:
        _raise(exc)


@router.patch("/activities/{activity_id}", response_model=SalesActivityRead)
def patch_activity(
    activity_id: UUID,
    payload: SalesActivityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_UPDATE_SALES_ACTIVITY)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No activity changes were sent")
    try:
        return work.update_activity(db, activity_id, changes, current_user)
    except ProTrackValidationError as exc:
        _raise(exc)
