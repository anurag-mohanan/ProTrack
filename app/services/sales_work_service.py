"""Account notes, activities, and the sales work summary.

These writes never change Account IDs, source rows, or import history.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.models.enums import ActivityAction, EntityType
from app.models.models import Customer, User
from app.models.sales import (
    CustomerSalesProfile,
    SalesAccountActivity,
    SalesAccountNote,
    SalesPriority,
    SalesQualificationStatus,
    SalesResearchStatus,
)
from app.services.activity_service import log_activity
from app.services.sales_profile_service import owner_candidates

ACTIVITY_TYPES = {
    "research": "Research",
    "email": "Email",
    "phone_call": "Phone Call",
    "linkedin": "LinkedIn",
    "meeting": "Meeting",
    "follow_up": "Follow-up",
    "visit": "Visit",
    "other": "Other",
}


def list_notes(db: Session, customer_id: uuid.UUID) -> list[dict]:
    _customer(db, customer_id)
    rows = db.scalars(
        select(SalesAccountNote)
        .where(SalesAccountNote.customer_id == customer_id)
        .order_by(SalesAccountNote.created_at.desc())
    ).all()
    return [_note_payload(db, row) for row in rows]


def add_note(db: Session, customer_id: uuid.UUID, body: str, user: User) -> dict:
    _customer(db, customer_id)
    cleaned = body.strip()
    if not cleaned:
        raise ProTrackValidationError("A note needs text")
    row = SalesAccountNote(customer_id=customer_id, author_id=user.id, body=cleaned)
    db.add(row)
    db.flush()
    log_activity(
        db,
        user=user,
        entity_type=EntityType.customer,
        entity_id=customer_id,
        action=ActivityAction.customer_updated,
        old_value=None,
        new_value={"event": "sales_note_added", "customer_id": str(customer_id), "note_id": str(row.id)},
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(row)
    return _note_payload(db, row)


def list_activities(db: Session, customer_id: uuid.UUID) -> list[dict]:
    _customer(db, customer_id)
    rows = db.scalars(
        select(SalesAccountActivity)
        .where(SalesAccountActivity.customer_id == customer_id)
        .order_by(SalesAccountActivity.activity_on.desc(), SalesAccountActivity.created_at.desc())
    ).all()
    return [_activity_payload(db, row) for row in rows]


def add_activity(db: Session, customer_id: uuid.UUID, data: dict, user: User) -> dict:
    _customer(db, customer_id)
    activity_type = _activity_type(data.get("activity_type"))
    _owner(db, data.get("owner_user_id"))
    row = SalesAccountActivity(
        customer_id=customer_id,
        activity_type=activity_type,
        activity_on=data["activity_on"],
        owner_user_id=data.get("owner_user_id") or user.id,
        summary=(data.get("summary") or "").strip(),
        follow_up_on=data.get("follow_up_on"),
        outcome=(data.get("outcome") or "").strip() or None,
        priority=_priority(data.get("priority")),
        contact_id=_contact_for_activity(db, customer_id, data.get("contact_id")),
        created_by_id=user.id,
    )
    db.add(row)
    db.flush()
    log_activity(
        db,
        user=user,
        entity_type=EntityType.customer,
        entity_id=customer_id,
        action=ActivityAction.customer_updated,
        old_value=None,
        new_value={"event": "sales_activity_added", "customer_id": str(customer_id), "activity_id": str(row.id), "activity_type": activity_type},
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(row)
    return _activity_payload(db, row)


def update_activity(db: Session, activity_id: uuid.UUID, changes: dict, user: User) -> dict:
    row = db.get(SalesAccountActivity, activity_id)
    if row is None:
        raise ProTrackValidationError("Activity not found", status_code=404)
    before = {
        "follow_up_on": row.follow_up_on.isoformat() if row.follow_up_on else None,
        "priority": row.priority,
        "owner_user_id": str(row.owner_user_id) if row.owner_user_id else None,
        "completed": row.completed_at is not None,
    }
    if "activity_type" in changes and changes["activity_type"] is not None:
        row.activity_type = _activity_type(changes["activity_type"])
    if "activity_on" in changes and changes["activity_on"] is not None:
        row.activity_on = changes["activity_on"]
    if "owner_user_id" in changes:
        _owner(db, changes["owner_user_id"])
        row.owner_user_id = changes["owner_user_id"]
    if "summary" in changes and changes["summary"] is not None:
        row.summary = changes["summary"].strip()
    if "follow_up_on" in changes:
        row.follow_up_on = changes["follow_up_on"]
    if "outcome" in changes:
        row.outcome = (changes["outcome"] or "").strip() or None
    if "priority" in changes and changes["priority"] is not None:
        row.priority = _priority(changes["priority"])
    if changes.get("completed") is True:
        row.completed_at = datetime.now(timezone.utc)
        row.completed_by_id = user.id
    elif changes.get("completed") is False:
        row.completed_at = None
        row.completed_by_id = None
    db.add(row)
    db.flush()
    log_activity(
        db,
        user=user,
        entity_type=EntityType.customer,
        entity_id=row.customer_id,
        action=ActivityAction.customer_updated,
        old_value=before,
        new_value={"event": "sales_activity_updated", "customer_id": str(row.customer_id), "activity_id": str(row.id), "completed": row.completed_at is not None, "priority": row.priority, "follow_up_on": row.follow_up_on.isoformat() if row.follow_up_on else None, "owner_user_id": str(row.owner_user_id) if row.owner_user_id else None},
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(row)
    return _activity_payload(db, row)


def work_summary(db: Session) -> dict:
    total = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    cards = [
        {"key": "total", "label": "Total accounts", "count": total, "filter": {}},
        {"key": "not_reviewed", "label": "Not reviewed", "count": _qualification_count(db, "not_reviewed", include_blank=True), "filter": {"sales_qualification": "unreviewed"}},
        {"key": "researching", "label": "Under research", "count": _research_count(db, "in_progress"), "filter": {"sales_research": _lookup_id(db, SalesResearchStatus, "in_progress")}},
        {"key": "qualified", "label": "Qualified", "count": _qualification_count(db, "qualified", include_blank=False), "filter": {"sales_qualification": _lookup_id(db, SalesQualificationStatus, "qualified")}},
        {"key": "high_potential", "label": "High potential", "count": _priority_count(db, "high"), "filter": {"sales_potential": _lookup_id(db, SalesPriority, "high")}},
        {"key": "potential", "label": "Potential", "count": _qualification_count(db, "potential", include_blank=False), "filter": {"sales_qualification": _lookup_id(db, SalesQualificationStatus, "potential")}},
        {"key": "research_completed", "label": "Research completed", "count": _research_count(db, "completed"), "filter": {"sales_research": _lookup_id(db, SalesResearchStatus, "completed")}},
        {"key": "unassigned", "label": "Unassigned", "count": _unassigned_count(db), "filter": {"sales_owner_scope": "unassigned"}},
        {"key": "assigned", "label": "Assigned", "count": total - _unassigned_count(db), "filter": {"sales_owner_scope": "assigned"}},
        {"key": "due_today", "label": "Follow-ups due today", "count": _follow_count(db, "today"), "filter": {"follow_up": "today"}},
        {"key": "overdue", "label": "Overdue follow-ups", "count": _follow_count(db, "overdue"), "filter": {"follow_up": "overdue"}},
        {"key": "upcoming", "label": "Upcoming follow-ups", "count": _follow_count(db, "upcoming"), "filter": {"follow_up": "upcoming"}},
        {"key": "needs_review", "label": "Needs review", "count": _research_count(db, "needs_review"), "filter": {"sales_research": "needs_review"}},
    ]
    owners = []
    for person in owner_candidates(db):
        count = int(
            db.scalar(
                select(func.count())
                .select_from(CustomerSalesProfile)
                .where(CustomerSalesProfile.owner_user_id == person.id)
            )
            or 0
        )
        if count:
            owners.append(
                {
                    "user_id": person.id,
                    "name": f"{person.first_name} {person.last_name}".strip(),
                    "count": count,
                    "not_reviewed": _owned_status_count(db, person.id, CustomerSalesProfile.qualification_status_id, SalesQualificationStatus, "not_reviewed", include_blank=True),
                    "researching": _owned_status_count(db, person.id, CustomerSalesProfile.research_status_id, SalesResearchStatus, "in_progress"),
                    "qualified": _owned_status_count(db, person.id, CustomerSalesProfile.qualification_status_id, SalesQualificationStatus, "qualified"),
                    "high_potential": _owned_status_count(db, person.id, CustomerSalesProfile.priority_id, SalesPriority, "high"),
                    "follow_ups_due": _owned_follow_count(db, person.id),
                }
            )
    owners.sort(key=lambda row: (-row["count"], row["name"]))
    return {"cards": cards, "owners": owners}


def _owned_status_count(db: Session, owner_id, column, model, code: str, *, include_blank: bool = False) -> int:
    lookup_id = _lookup_uuid(db, model, code)
    clause = column.is_(None) | (column == lookup_id) if include_blank else column == lookup_id
    return int(
        db.scalar(
            select(func.count())
            .select_from(CustomerSalesProfile)
            .where(CustomerSalesProfile.owner_user_id == owner_id, clause)
        )
        or 0
    )


def _owned_follow_count(db: Session, owner_id) -> int:
    today = date.today()
    return int(
        db.scalar(
            select(func.count(func.distinct(CustomerSalesProfile.customer_id)))
            .select_from(CustomerSalesProfile)
            .where(
                CustomerSalesProfile.owner_user_id == owner_id,
                exists(
                    select(SalesAccountActivity.id).where(
                        SalesAccountActivity.customer_id == CustomerSalesProfile.customer_id,
                        SalesAccountActivity.completed_at.is_(None),
                        SalesAccountActivity.follow_up_on.is_not(None),
                        SalesAccountActivity.follow_up_on <= today,
                    )
                ),
            )
        )
        or 0
    )


def _qualification_count(db: Session, code: str, *, include_blank: bool) -> int:
    lookup_id = _lookup_uuid(db, SalesQualificationStatus, code)
    if include_blank:
        with_profile = int(db.scalar(select(func.count()).select_from(CustomerSalesProfile)) or 0)
        total = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
        blank_profiles = int(
            db.scalar(
                select(func.count())
                .select_from(CustomerSalesProfile)
                .where(
                    or_(
                        CustomerSalesProfile.qualification_status_id.is_(None),
                        CustomerSalesProfile.qualification_status_id == lookup_id,
                    )
                )
            )
            or 0
        )
        return total - with_profile + blank_profiles
    return int(
        db.scalar(
            select(func.count())
            .select_from(CustomerSalesProfile)
            .where(CustomerSalesProfile.qualification_status_id == lookup_id)
        )
        or 0
    )


def _research_count(db: Session, code: str) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(CustomerSalesProfile)
            .where(CustomerSalesProfile.research_status_id == _lookup_uuid(db, SalesResearchStatus, code))
        )
        or 0
    )


def _priority_count(db: Session, code: str) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(CustomerSalesProfile)
            .where(CustomerSalesProfile.priority_id == _lookup_uuid(db, SalesPriority, code))
        )
        or 0
    )


def _unassigned_count(db: Session) -> int:
    total = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    assigned = int(
        db.scalar(
            select(func.count())
            .select_from(CustomerSalesProfile)
            .where(CustomerSalesProfile.owner_user_id.is_not(None))
        )
        or 0
    )
    return total - assigned


def _follow_count(db: Session, kind: str) -> int:
    today = date.today()
    column = SalesAccountActivity.follow_up_on
    when = column < today
    if kind == "today":
        when = column == today
    elif kind == "upcoming":
        when = column > today
    return int(
        db.scalar(
            select(func.count(func.distinct(SalesAccountActivity.customer_id))).where(
                SalesAccountActivity.completed_at.is_(None),
                column.is_not(None),
                when,
            )
        )
        or 0
    )


def _lookup_id(db: Session, model, code: str) -> str:
    found = _lookup_uuid(db, model, code)
    return "" if found is None else str(found)


def _lookup_uuid(db: Session, model, code: str):
    return db.scalar(select(model.id).where(model.code == code))


def _customer(db: Session, customer_id: uuid.UUID) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found", status_code=404)
    return customer


def _contact_for_activity(db: Session, customer_id: uuid.UUID, contact_id):
    if not contact_id:
        return None
    from app.models.sales import SalesContact

    try:
        parsed = uuid.UUID(str(contact_id))
    except ValueError as exc:
        raise ProTrackValidationError("Choose a contact on this account") from exc
    contact = db.get(SalesContact, parsed)
    if contact is None or contact.customer_id != customer_id:
        raise ProTrackValidationError("Choose a contact on this account")
    return contact.id


def _priority(value) -> str:
    code = str(value or "normal").strip().lower()
    if code not in {"urgent", "high", "normal", "low"}:
        raise ProTrackValidationError("Choose a follow-up priority")
    return code


def _activity_type(value: str | None) -> str:
    code = (value or "").strip()
    if code not in ACTIVITY_TYPES:
        raise ProTrackValidationError("Choose a supported activity type")
    return code


def _owner(db: Session, owner_id) -> None:
    if owner_id is None:
        return
    from app.models.enums import UserType

    owner = db.get(User, owner_id)
    if owner is None or not owner.is_active or owner.is_deleted or owner.is_archived or owner.user_type != UserType.employee:
        raise ProTrackValidationError("The responsible user must be an active employee")


def _note_payload(db: Session, row: SalesAccountNote) -> dict:
    author = db.get(User, row.author_id)
    name = f"{author.first_name} {author.last_name}".strip() if author else ""
    return {
        "id": row.id,
        "customer_id": row.customer_id,
        "author_id": row.author_id,
        "author_name": name,
        "body": row.body,
        "created_at": row.created_at,
    }


def _activity_payload(db: Session, row: SalesAccountActivity) -> dict:
    owner = db.get(User, row.owner_user_id) if row.owner_user_id else None
    return {
        "id": row.id,
        "customer_id": row.customer_id,
        "activity_type": row.activity_type,
        "activity_type_label": ACTIVITY_TYPES.get(row.activity_type, row.activity_type),
        "activity_on": row.activity_on,
        "owner_user_id": row.owner_user_id,
        "owner_name": f"{owner.first_name} {owner.last_name}".strip() if owner else None,
        "summary": row.summary,
        "follow_up_on": row.follow_up_on,
        "outcome": row.outcome,
        "priority": getattr(row, "priority", None) or "normal",
        "completed_at": row.completed_at,
        "completed_by_id": getattr(row, "completed_by_id", None),
        "created_at": row.created_at,
        "contact_id": row.contact_id,
    }
