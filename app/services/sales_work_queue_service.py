"""One follow-up queue over account activities, including those linked to a contact.

The activity owner is the follow-up owner. Changing an account or contact owner does not move it.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.models.models import Customer, User
from app.models.sales import (
    CustomerSalesProfile,
    SalesAccountActivity,
    SalesContact,
    SalesContactInfluence,
    SalesContactRelationship,
    SalesContactRole,
    SalesContactRoleLink,
    SalesPriority,
    SalesQualificationStatus,
)
from app.services.sales_work_service import ACTIVITY_TYPES

PRIORITIES = ("urgent", "high", "normal", "low")
QUEUES = {"my_work", "overdue", "due_today", "upcoming", "completed", "open", "unassigned"}


def list_queue(db: Session, user: User, *, page: int, page_size: int, sort: str, filters: dict) -> dict:
    stmt = _filtered(db, user, filters)
    total = int(db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0)
    rows = list(db.scalars(_sort(stmt, sort).offset((page - 1) * page_size).limit(page_size)).all())
    return {"items": [_item(db, row) for row in rows], "total": total, "page": page, "page_size": page_size}


def summary(db: Session, user: User) -> dict:
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    open_rows = _open(db)
    completed_week = _completed_between(db, week_start, week_end)
    due_through_week = [row for row in open_rows if row.follow_up_on and row.follow_up_on <= week_end]
    denominator = len(completed_week) + len(due_through_week)
    rate = None if denominator == 0 else round(len(completed_week) / denominator, 4)
    owners = []
    for person in _employees(db):
        owned = [row for row in open_rows if row.owner_user_id == person.id]
        done = [row for row in completed_week if row.owner_user_id == person.id]
        if not owned and not done:
            continue
        owners.append({
            "user_id": person.id,
            "name": _person(person),
            "open": len(owned),
            "overdue": sum(row.follow_up_on < today for row in owned),
            "due_today": sum(row.follow_up_on == today for row in owned),
            "upcoming": sum(row.follow_up_on > today for row in owned),
            "completed_this_week": len(done),
        })
    return {
        "open": len(open_rows),
        "overdue": sum(row.follow_up_on < today for row in open_rows),
        "due_today": sum(row.follow_up_on == today for row in open_rows),
        "upcoming_7_days": sum(today < row.follow_up_on <= today + timedelta(days=7) for row in open_rows),
        "unassigned": sum(row.owner_user_id is None for row in open_rows),
        "completed_this_week": len(completed_week),
        "my_open": sum(row.owner_user_id == user.id for row in open_rows),
        "completion_rate": rate,
        "completion_rate_basis": "Completed follow-ups this calendar week divided by those completions plus open follow-ups due on or before Sunday. Null when that denominator is zero.",
        "owners": owners,
    }


def gaps(db: Session) -> dict:
    covered_accounts = set(db.scalars(select(SalesAccountActivity.customer_id).where(SalesAccountActivity.follow_up_on.is_not(None), SalesAccountActivity.completed_at.is_(None))).all())
    covered_contacts = set(db.scalars(select(SalesAccountActivity.contact_id).where(SalesAccountActivity.contact_id.is_not(None), SalesAccountActivity.follow_up_on.is_not(None), SalesAccountActivity.completed_at.is_(None))).all())
    return {
        "qualified_accounts": _account_gap(db, covered_accounts, qualification="qualified"),
        "high_potential_accounts": _account_gap(db, covered_accounts, potential="high"),
        "decision_makers": _contact_gap(db, covered_contacts, "decision_maker"),
        "strong_influencers": _contact_gap(db, covered_contacts, "strong_influencer"),
    }


def _filtered(db: Session, user: User, filters: dict):
    today = date.today()
    queue = str(filters.get("queue") or "open")
    if queue not in QUEUES:
        raise ProTrackValidationError("Choose a work queue")
    stmt = select(SalesAccountActivity).where(SalesAccountActivity.follow_up_on.is_not(None))
    if queue == "completed":
        stmt = stmt.where(SalesAccountActivity.completed_at.is_not(None))
    else:
        stmt = stmt.where(SalesAccountActivity.completed_at.is_(None))
        if queue == "overdue":
            stmt = stmt.where(SalesAccountActivity.follow_up_on < today)
        elif queue == "due_today":
            stmt = stmt.where(SalesAccountActivity.follow_up_on == today)
        elif queue == "upcoming":
            stmt = stmt.where(SalesAccountActivity.follow_up_on > today)
        elif queue == "unassigned":
            stmt = stmt.where(SalesAccountActivity.owner_user_id.is_(None))
    if queue == "my_work":
        stmt = stmt.where(SalesAccountActivity.owner_user_id == user.id)
    elif filters.get("owner_user_id"):
        stmt = stmt.where(SalesAccountActivity.owner_user_id == _uuid(filters["owner_user_id"], "Choose an employee"))
    if filters.get("customer_id"):
        stmt = stmt.where(SalesAccountActivity.customer_id == _uuid(filters["customer_id"], "Choose an account"))
    if filters.get("contact_id"):
        stmt = stmt.where(SalesAccountActivity.contact_id == _uuid(filters["contact_id"], "Choose a contact"))
    if filters.get("priority"):
        code = str(filters["priority"]).strip().lower()
        if code not in PRIORITIES:
            raise ProTrackValidationError("Choose a follow-up priority")
        stmt = stmt.where(SalesAccountActivity.priority == code)
    if filters.get("country"):
        stmt = stmt.where(SalesAccountActivity.customer_id.in_(select(Customer.id).where(func.lower(Customer.country) == str(filters["country"]).strip().lower())))
    if filters.get("qualification"):
        stmt = stmt.where(SalesAccountActivity.customer_id.in_(_profile_ids(db, qualification=filters["qualification"])))
    if filters.get("potential"):
        stmt = stmt.where(SalesAccountActivity.customer_id.in_(_profile_ids(db, potential=filters["potential"])))
    if filters.get("relationship"):
        status_id = db.scalar(select(SalesContactRelationship.id).where(SalesContactRelationship.code == str(filters["relationship"])))
        stmt = stmt.where(SalesAccountActivity.contact_id.in_(select(SalesContact.id).where(SalesContact.relationship_status_id == status_id)))
    if filters.get("role_id"):
        role_id = _uuid(filters["role_id"], "Choose a role")
        stmt = stmt.where(SalesAccountActivity.contact_id.in_(select(SalesContactRoleLink.contact_id).where(SalesContactRoleLink.role_id == role_id)))
    return stmt


def _sort(stmt, sort: str):
    descending = str(sort or "").startswith("-")
    key = str(sort or "follow_up").lstrip("-")
    if key == "priority":
        column = case(
            (SalesAccountActivity.priority == "urgent", 0),
            (SalesAccountActivity.priority == "high", 1),
            (SalesAccountActivity.priority == "low", 3),
            else_=2,
        )
    elif key == "account":
        column = select(Customer.name).where(Customer.id == SalesAccountActivity.customer_id).scalar_subquery()
    elif key == "contact":
        column = select(SalesContact.last_name).where(SalesContact.id == SalesAccountActivity.contact_id).scalar_subquery()
    elif key == "owner":
        column = select(User.last_name).where(User.id == SalesAccountActivity.owner_user_id).scalar_subquery()
    else:
        column = SalesAccountActivity.follow_up_on
    ordered = column.desc() if descending else column.asc()
    return stmt.order_by(ordered, SalesAccountActivity.id.asc())


def _item(db: Session, row: SalesAccountActivity) -> dict:
    customer = db.get(Customer, row.customer_id)
    contact = db.get(SalesContact, row.contact_id) if row.contact_id else None
    profile = db.get(CustomerSalesProfile, row.customer_id)
    owner = db.get(User, row.owner_user_id) if row.owner_user_id else None
    account_owner = db.get(User, profile.owner_user_id) if profile and profile.owner_user_id else None
    contact_owner = db.get(User, contact.owner_user_id) if contact and contact.owner_user_id else None
    roles = []
    if contact is not None:
        roles = [role.name for role in db.scalars(select(SalesContactRole).join(SalesContactRoleLink, SalesContactRoleLink.role_id == SalesContactRole.id).where(SalesContactRoleLink.contact_id == contact.id)).all()]
    last_on = db.scalar(select(func.max(SalesAccountActivity.activity_on)).where(SalesAccountActivity.customer_id == row.customer_id, SalesAccountActivity.id != row.id))
    return {
        "id": row.id,
        "summary": row.summary,
        "outcome": row.outcome,
        "activity_type": row.activity_type,
        "activity_type_label": ACTIVITY_TYPES.get(row.activity_type, row.activity_type),
        "activity_on": row.activity_on,
        "follow_up_on": row.follow_up_on,
        "priority": row.priority or "normal",
        "completed_at": row.completed_at,
        "customer_id": row.customer_id,
        "account_name": customer.name if customer else "",
        "account_code": customer.code if customer else "",
        "contact_id": row.contact_id,
        "contact_name": f"{contact.first_name} {contact.last_name}".strip() if contact else None,
        "contact_title": contact.job_title if contact else None,
        "contact_roles": roles,
        "contact_influence": contact.influence.name if contact and contact.influence else None,
        "qualification_name": profile.qualification_status.name if profile and profile.qualification_status else "Not Reviewed",
        "potential_name": profile.priority.name if profile and profile.priority else "Not Assessed",
        "account_owner_name": _person(account_owner) if account_owner else "Unassigned",
        "contact_owner_name": _person(contact_owner) if contact_owner else None,
        "owner_user_id": row.owner_user_id,
        "owner_name": _person(owner) if owner else "Unassigned",
        "last_interaction_on": last_on,
    }


def _open(db: Session) -> list[SalesAccountActivity]:
    return list(db.scalars(select(SalesAccountActivity).where(SalesAccountActivity.follow_up_on.is_not(None), SalesAccountActivity.completed_at.is_(None))).all())


def _completed_between(db: Session, start: date, end: date) -> list[SalesAccountActivity]:
    rows = db.scalars(select(SalesAccountActivity).where(SalesAccountActivity.follow_up_on.is_not(None), SalesAccountActivity.completed_at.is_not(None))).all()
    return [row for row in rows if start <= row.completed_at.date() <= end]


def _employees(db: Session):
    from app.models.enums import UserType

    return db.scalars(select(User).where(User.user_type == UserType.employee, User.is_active.is_(True), User.is_deleted.is_(False), User.is_archived.is_(False)).order_by(User.last_name)).all()


def _account_gap(db: Session, covered: set, *, qualification: str | None = None, potential: str | None = None) -> dict:
    stmt = select(Customer).join(CustomerSalesProfile, CustomerSalesProfile.customer_id == Customer.id)
    if qualification:
        stmt = stmt.join(SalesQualificationStatus, SalesQualificationStatus.id == CustomerSalesProfile.qualification_status_id).where(SalesQualificationStatus.code == qualification)
    if potential:
        stmt = stmt.join(SalesPriority, SalesPriority.id == CustomerSalesProfile.priority_id).where(SalesPriority.code == potential)
    rows = [row for row in db.scalars(stmt.order_by(Customer.name)).all() if row.id not in covered]
    return {"count": len(rows), "items": [{"id": row.id, "code": row.code, "name": row.name} for row in rows[:25]]}


def _contact_gap(db: Session, covered: set, influence_code: str) -> dict:
    stmt = (
        select(SalesContact)
        .join(SalesContactInfluence, SalesContactInfluence.id == SalesContact.influence_id)
        .where(SalesContactInfluence.code == influence_code)
        .order_by(SalesContact.last_name, SalesContact.first_name)
    )
    rows = [row for row in db.scalars(stmt).all() if row.id not in covered]
    items = []
    for row in rows[:25]:
        customer = db.get(Customer, row.customer_id)
        items.append({"id": row.id, "name": f"{row.first_name} {row.last_name}".strip(), "customer_id": row.customer_id, "account_name": customer.name if customer else ""})
    return {"count": len(rows), "items": items}


def _profile_ids(db: Session, qualification: str | None = None, potential: str | None = None):
    stmt = select(CustomerSalesProfile.customer_id)
    if qualification:
        stmt = stmt.join(SalesQualificationStatus, SalesQualificationStatus.id == CustomerSalesProfile.qualification_status_id).where(SalesQualificationStatus.code == str(qualification))
    if potential:
        stmt = stmt.join(SalesPriority, SalesPriority.id == CustomerSalesProfile.priority_id).where(SalesPriority.code == str(potential))
    return stmt


def _person(user: User | None) -> str:
    if user is None:
        return "Unassigned"
    return f"{user.first_name} {user.last_name}".strip()


def _uuid(value, message: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except ValueError as exc:
        raise ProTrackValidationError(message) from exc
