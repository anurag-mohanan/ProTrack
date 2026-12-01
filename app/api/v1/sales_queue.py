"""Saved sales views and bulk field updates."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import (
    SPECIAL_ASSIGN_SALES_OWNER,
    SPECIAL_CHANGE_SALES_PRIORITY,
    SPECIAL_CHANGE_SALES_QUALIFICATION,
    SPECIAL_CHANGE_SALES_RESEARCH,
    SPECIAL_MANAGE_SHARED_SALES_VIEWS,
    SPECIAL_SAVE_SALES_VIEW,
    SPECIAL_VIEW_SALES_PROFILE,
)
from app.core.exceptions import ProTrackValidationError
from app.core.permissions import user_holds_special
from app.models.models import User
from app.schemas.sales_queue import (
    SalesBulkPreview,
    SalesBulkRequest,
    SalesBulkResult,
    SalesViewList,
    SalesViewRead,
    SalesViewUpdate,
    SalesViewWrite,
)
from app.services import sales_queue_service as queues

router = APIRouter(prefix="/sales", tags=["sales"])

_ACTION_PERMISSION = {
    "assign_owner": SPECIAL_ASSIGN_SALES_OWNER,
    "qualification": SPECIAL_CHANGE_SALES_QUALIFICATION,
    "research": SPECIAL_CHANGE_SALES_RESEARCH,
    "potential": SPECIAL_CHANGE_SALES_PRIORITY,
}


def _require(db: Session, user: User, permission: str) -> None:
    if not user_holds_special(db, user, permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sales access denied")


def _raise(exc: ProTrackValidationError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/views", response_model=SalesViewList)
def get_views(
    surface: str = Query("accounts"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    return queues.list_views(db, current_user, surface=surface)


@router.post("/views", response_model=SalesViewRead, status_code=status.HTTP_201_CREATED)
def post_view(payload: SalesViewWrite, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_SAVE_SALES_VIEW)
    if payload.shared:
        _require(db, current_user, SPECIAL_MANAGE_SHARED_SALES_VIEWS)
    try:
        return queues.create_view(db, current_user, payload.model_dump())
    except ProTrackValidationError as exc:
        _raise(exc)


@router.patch("/views/{view_id}", response_model=SalesViewRead)
def patch_view(
    view_id: UUID,
    payload: SalesViewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_SAVE_SALES_VIEW)
    if payload.shared:
        _require(db, current_user, SPECIAL_MANAGE_SHARED_SALES_VIEWS)
    try:
        return queues.update_view(
            db,
            current_user,
            view_id,
            payload.model_dump(exclude_unset=True),
            can_manage_shared=user_holds_special(db, current_user, SPECIAL_MANAGE_SHARED_SALES_VIEWS),
        )
    except ProTrackValidationError as exc:
        _raise(exc)


@router.delete("/views/{view_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_view(view_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_SAVE_SALES_VIEW)
    try:
        queues.delete_view(
            db,
            current_user,
            view_id,
            can_manage_shared=user_holds_special(db, current_user, SPECIAL_MANAGE_SHARED_SALES_VIEWS),
        )
    except ProTrackValidationError as exc:
        _raise(exc)


@router.post("/views/{view_id}/duplicate", response_model=SalesViewRead, status_code=status.HTTP_201_CREATED)
def copy_view(view_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_SAVE_SALES_VIEW)
    try:
        return queues.duplicate_view(db, current_user, view_id)
    except ProTrackValidationError as exc:
        _raise(exc)


@router.post("/bulk/preview", response_model=SalesBulkPreview)
def preview_bulk(payload: SalesBulkRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    permission = _ACTION_PERMISSION.get(payload.action)
    if permission is None:
        raise HTTPException(status_code=422, detail="Choose a supported bulk action")
    _require(db, current_user, permission)
    try:
        return queues.preview_bulk(db, payload.model_dump())
    except ProTrackValidationError as exc:
        _raise(exc)


@router.post("/bulk", response_model=SalesBulkResult)
def apply_bulk(payload: SalesBulkRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    permission = _ACTION_PERMISSION.get(payload.action)
    if permission is None:
        raise HTTPException(status_code=422, detail="Choose a supported bulk action")
    _require(db, current_user, permission)
    try:
        return queues.apply_bulk(db, current_user, payload.model_dump())
    except ProTrackValidationError as exc:
        _raise(exc)


@router.get("/bulk/history", response_model=list[SalesBulkResult])
def get_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_PROFILE)
    return queues.history(db)
