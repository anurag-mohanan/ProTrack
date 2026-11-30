"""Unified account and contact follow-up queue."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import SPECIAL_VIEW_SALES_PROFILE
from app.core.exceptions import ProTrackValidationError
from app.core.permissions import user_holds_special
from app.models.models import User
from app.services import sales_work_queue_service as queue

router = APIRouter(prefix="/sales/work-queue", tags=["sales"])


def _require(db: Session, user: User) -> None:
    if not user_holds_special(db, user, SPECIAL_VIEW_SALES_PROFILE):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sales access denied")


@router.get("")
def get_queue(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    sort: str = "follow_up",
    queue_name: str = Query("open", alias="queue"),
    customer_id: str | None = None,
    contact_id: str | None = None,
    country: str | None = None,
    qualification: str | None = None,
    potential: str | None = None,
    role_id: str | None = None,
    relationship: str | None = None,
    owner_user_id: str | None = None,
    priority: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require(db, current_user)
    filters = {
        "queue": queue_name,
        "customer_id": customer_id,
        "contact_id": contact_id,
        "country": country,
        "qualification": qualification,
        "potential": potential,
        "role_id": role_id,
        "relationship": relationship,
        "owner_user_id": owner_user_id,
        "priority": priority,
    }
    try:
        return queue.list_queue(db, current_user, page=page, page_size=page_size, sort=sort, filters=filters)
    except ProTrackValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/summary")
def get_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user)
    return queue.summary(db, current_user)


@router.get("/gaps")
def get_gaps(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require(db, current_user)
    return queue.gaps(db)
