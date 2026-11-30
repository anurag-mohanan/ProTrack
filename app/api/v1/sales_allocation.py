"""Portfolio summary and confirmed account allocation."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import (
    SPECIAL_ASSIGN_SALES_OWNER,
    SPECIAL_EXECUTE_SALES_ALLOCATION,
    SPECIAL_PREVIEW_SALES_ALLOCATION,
    SPECIAL_SET_SALES_ALLOCATION_TARGET,
    SPECIAL_VIEW_SALES_ALLOCATION_HISTORY,
    SPECIAL_VIEW_SALES_PORTFOLIO,
)
from app.core.exceptions import ProTrackValidationError
from app.core.permissions import user_holds_special
from app.models.models import User
from app.schemas.sales_allocation import (
    SalesAllocationHistory,
    SalesAllocationPreview,
    SalesAllocationRequest,
    SalesPortfolio,
    SalesTargetRead,
    SalesTargetWrite,
)
from app.schemas.sales_queue import SalesBulkResult
from app.services import sales_allocation_service as allocation

router = APIRouter(prefix="/sales", tags=["sales"])


def _require(db: Session, user: User, permission: str) -> None:
    if not user_holds_special(db, user, permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sales access denied")


def _raise(exc: ProTrackValidationError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/portfolio", response_model=SalesPortfolio)
def get_portfolio(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_PORTFOLIO)
    return allocation.portfolio(db)


@router.put("/allocation-targets/{user_id}", response_model=SalesTargetRead)
def put_target(
    user_id: UUID,
    payload: SalesTargetWrite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_SET_SALES_ALLOCATION_TARGET)
    try:
        return allocation.save_target(db, current_user, user_id, payload.model_dump(exclude_unset=True))
    except ProTrackValidationError as exc:
        _raise(exc)


@router.post("/allocations/preview", response_model=SalesAllocationPreview)
def preview_allocation(
    payload: SalesAllocationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_PREVIEW_SALES_ALLOCATION)
    try:
        return allocation.preview_allocation(db, payload.model_dump())
    except ProTrackValidationError as exc:
        _raise(exc)


@router.post("/allocations", response_model=SalesBulkResult)
def execute_allocation(
    payload: SalesAllocationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user, SPECIAL_EXECUTE_SALES_ALLOCATION)
    _require(db, current_user, SPECIAL_ASSIGN_SALES_OWNER)
    try:
        return allocation.execute_allocation(db, current_user, payload.model_dump())
    except ProTrackValidationError as exc:
        _raise(exc)


@router.get("/allocations/history", response_model=list[SalesAllocationHistory])
def get_allocation_history(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user, SPECIAL_VIEW_SALES_ALLOCATION_HISTORY)
    return allocation.allocation_history(db)
