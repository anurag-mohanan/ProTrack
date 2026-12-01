"""Sales profile reads and writes. Does not create customers or research rows."""

from __future__ import annotations

import re
import uuid
from typing import Any

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ProTrackValidationError
from app.models.enums import ActivityAction, EntityType, UserType
from app.models.models import Customer, User
from app.models.sales import (
    CustomerSalesProfile,
    SalesAccountActivity,
    SalesAccountType,
    SalesPriority,
    SalesQualificationStatus,
    SalesRelationshipStatus,
    SalesResearchStatus,
)
from app.services.activity_service import log_activity

LOOKUP_MODELS = {
    "account-types": SalesAccountType,
    "relationship-statuses": SalesRelationshipStatus,
    "priorities": SalesPriority,
    "qualification-statuses": SalesQualificationStatus,
    "research-statuses": SalesResearchStatus,
}

ACCOUNT_TYPE_SEED = (
    ("existing_customer", "Existing Customer"),
    ("prospect", "Prospect"),
    ("potential_customer", "Potential Customer"),
    ("strategic_account", "Strategic Account"),
    ("engineering_partner", "Engineering Partner"),
    ("former_customer", "Former Customer"),
    ("other", "Other"),
)
RELATIONSHIP_SEED = (
    ("active", "Active Relationship"),
    ("developing", "Developing Relationship"),
    ("new", "New Relationship"),
    ("dormant", "Dormant"),
    ("inactive", "Inactive"),
    ("former", "Former Relationship"),
)
PRIORITY_SEED = (
    ("not_assessed", "Not Assessed"),
    ("low", "Low"),
    ("medium", "Medium"),
    ("normal", "Normal"),
    ("high", "High"),
    ("strategic", "Strategic"),
)
QUALIFICATION_SEED = (
    ("not_reviewed", "Not Reviewed"),
    ("researching", "Researching"),
    ("qualified", "Qualified"),
    ("high_potential", "High Potential"),
    ("potential", "Potential"),
    ("low_potential", "Low Potential"),
    ("not_relevant", "Not Relevant"),
    ("existing_customer", "Existing Customer"),
    ("on_hold", "On Hold"),
)
RESEARCH_SEED = (
    ("not_started", "Not Started"),
    ("in_progress", "In Progress"),
    ("completed", "Research Completed"),
    ("needs_review", "Needs Review"),
)


def ensure_sales_lookups(db: Session) -> int:
    """Insert missing classification options. Does not assign them to customers."""
    created = 0
    created += _seed(db, SalesAccountType, ACCOUNT_TYPE_SEED)
    created += _seed(db, SalesRelationshipStatus, RELATIONSHIP_SEED)
    created += _seed(db, SalesPriority, PRIORITY_SEED)
    created += _seed(db, SalesQualificationStatus, QUALIFICATION_SEED)
    created += _seed(db, SalesResearchStatus, RESEARCH_SEED)
    if created:
        db.flush()
    return created


def _seed(db: Session, model, rows: tuple[tuple[str, str], ...]) -> int:
    existing = {row.code for row in db.scalars(select(model)).all()}
    created = 0
    for index, (code, name) in enumerate(rows, start=1):
        if code in existing:
            continue
        db.add(model(code=code, name=name, sort_order=index, is_active=True))
        created += 1
    return created


def list_lookups(db: Session, *, active_only: bool = False) -> dict[str, list]:
    ensure_sales_lookups(db)
    out = {}
    for kind, model in LOOKUP_MODELS.items():
        stmt = select(model).order_by(model.sort_order, model.name)
        if active_only:
            stmt = stmt.where(model.is_active.is_(True))
        out[kind] = list(db.scalars(stmt).all())
    return out


def create_lookup(db: Session, kind: str, *, name: str, code: str | None, description: str | None, sort_order: int | None, user: User):
    model = _lookup_model(kind)
    cleaned = name.strip()
    if not cleaned:
        raise ProTrackValidationError("Name is required")
    slug = _slug(code or cleaned)
    if db.scalar(select(model).where(model.code == slug)) is not None:
        raise ProTrackValidationError("That code is already in use", status_code=409)
    order = sort_order
    if order is None:
        current = db.scalars(select(model.sort_order)).all()
        order = (max(current) if current else 0) + 1
    row = model(code=slug, name=cleaned, description=description, sort_order=order, is_active=True)
    db.add(row)
    db.flush()
    _log_lookup(db, user, row, None, _lookup_snapshot(row), "sales_lookup_created")
    db.commit()
    db.refresh(row)
    return row


def update_lookup(db: Session, kind: str, lookup_id: uuid.UUID, changes: dict, user: User):
    model = _lookup_model(kind)
    row = db.get(model, lookup_id)
    if row is None:
        raise ProTrackValidationError("Classification not found", status_code=404)
    before = _lookup_snapshot(row)
    if "name" in changes and changes["name"] is not None:
        cleaned = str(changes["name"]).strip()
        if not cleaned:
            raise ProTrackValidationError("Name is required")
        row.name = cleaned
    if "description" in changes:
        row.description = changes["description"]
    if "sort_order" in changes and changes["sort_order"] is not None:
        row.sort_order = int(changes["sort_order"])
    if "is_active" in changes and changes["is_active"] is not None:
        row.is_active = bool(changes["is_active"])
    db.add(row)
    db.flush()
    _log_lookup(db, user, row, before, _lookup_snapshot(row), "sales_lookup_updated")
    db.commit()
    db.refresh(row)
    return row


def get_state(db: Session, customer_id: uuid.UUID) -> tuple[Customer, CustomerSalesProfile | None]:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found", status_code=404)
    profile = db.scalar(
        select(CustomerSalesProfile)
        .where(CustomerSalesProfile.customer_id == customer_id)
        .options(
            selectinload(CustomerSalesProfile.account_type),
            selectinload(CustomerSalesProfile.relationship_status),
            selectinload(CustomerSalesProfile.priority),
            selectinload(CustomerSalesProfile.qualification_status),
            selectinload(CustomerSalesProfile.research_status),
            selectinload(CustomerSalesProfile.owner),
        )
    )
    return customer, profile


def summaries(db: Session, customer_ids: list[uuid.UUID]) -> list[dict]:
    if not customer_ids:
        return []
    rows = db.scalars(
        select(CustomerSalesProfile)
        .where(CustomerSalesProfile.customer_id.in_(customer_ids))
        .options(
            selectinload(CustomerSalesProfile.account_type),
            selectinload(CustomerSalesProfile.relationship_status),
            selectinload(CustomerSalesProfile.priority),
            selectinload(CustomerSalesProfile.qualification_status),
            selectinload(CustomerSalesProfile.research_status),
            selectinload(CustomerSalesProfile.owner),
        )
    ).all()
    by_id = {row.customer_id: row for row in rows}
    activity = _activity_marks(db, customer_ids)
    result = []
    for customer_id in customer_ids:
        marks = activity.get(customer_id, {})
        profile = by_id.get(customer_id)
        if profile is None:
            result.append(
                {
                    "customer_id": customer_id,
                    "has_profile": False,
                    "profile_status": "not_created",
                    "qualification_name": "Not Reviewed",
                    "research_name": "Not Started",
                    "potential_name": "Not Assessed",
                    "last_activity_on": marks.get("last_activity_on"),
                    "next_follow_up_on": marks.get("next_follow_up_on"),
                }
            )
            continue
        snap = _profile_names(profile)
        result.append(
            {
                "customer_id": customer_id,
                "has_profile": True,
                "profile_status": "created",
                "account_type_name": snap["account_type"],
                "relationship_status_name": snap["relationship_status"],
                "priority_name": snap["priority"],
                "potential_name": snap["priority"] or "Not Assessed",
                "qualification_name": snap["qualification"] or "Not Reviewed",
                "research_name": snap["research"] or "Not Started",
                "owner_name": snap["owner"],
                "last_activity_on": marks.get("last_activity_on"),
                "next_follow_up_on": marks.get("next_follow_up_on"),
            }
        )
    return result


def owner_candidates(db: Session) -> list[User]:
    return list(
        db.scalars(
            select(User)
            .where(
                User.is_active.is_(True),
                User.is_deleted.is_(False),
                User.is_archived.is_(False),
                User.user_type == UserType.employee,
            )
            .order_by(User.first_name, User.last_name)
        ).all()
    )


def create_profile(db: Session, customer_id: uuid.UUID, data: dict, user: User) -> CustomerSalesProfile:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found", status_code=404)
    existing = db.get(CustomerSalesProfile, customer_id)
    if existing is not None:
        raise ProTrackValidationError("This customer already has a sales profile", status_code=409)
    _validate_values(db, data)
    profile = CustomerSalesProfile(
        customer_id=customer_id,
        created_by_id=user.id,
        updated_by_id=user.id,
    )
    _apply_profile_fields(profile, data)
    db.add(profile)
    db.flush()
    db.refresh(profile)
    _load_names(db, profile)
    after = _profile_snapshot(profile)
    log_activity(
        db,
        user=user,
        entity_type=EntityType.customer,
        entity_id=customer_id,
        action=ActivityAction.customer_updated,
        old_value=None,
        new_value={"event": "sales_profile_created", "customer_id": str(customer_id), **after},
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(profile)
    return profile


def update_profile(db: Session, customer_id: uuid.UUID, changes: dict, user: User) -> CustomerSalesProfile:
    profile = db.get(CustomerSalesProfile, customer_id)
    if profile is None:
        raise ProTrackValidationError("Sales profile not found", status_code=404)
    _load_names(db, profile)
    before = _profile_snapshot(profile)
    _validate_values(db, changes)
    _apply_profile_fields(profile, changes)
    profile.updated_by_id = user.id
    db.add(profile)
    db.flush()
    db.expire(profile, ["account_type", "relationship_status", "priority", "qualification_status", "research_status", "owner"])
    _load_names(db, profile)
    after = _profile_snapshot(profile)
    diff = _diff(before, after)
    log_activity(
        db,
        user=user,
        entity_type=EntityType.customer,
        entity_id=customer_id,
        action=ActivityAction.customer_updated,
        old_value={"event": "sales_profile_updated", "customer_id": str(customer_id), **before},
        new_value={
            "event": "sales_profile_updated",
            "customer_id": str(customer_id),
            "changes": diff,
            **after,
        },
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(profile)
    return profile


def profile_payload(customer: Customer, profile: CustomerSalesProfile | None) -> dict:
    body: dict[str, Any] = {
        "customer_id": customer.id,
        "customer_name": customer.name,
        "customer_code": customer.code,
        "profile": None,
    }
    if profile is None:
        return body
    snap = _profile_snapshot(profile)
    body["profile"] = {
        "customer_id": profile.customer_id,
        "account_type_id": profile.account_type_id,
        "account_type_name": snap["account_type"],
        "relationship_status_id": profile.relationship_status_id,
        "relationship_status_name": snap["relationship_status"],
        "priority_id": profile.priority_id,
        "priority_name": snap["priority"],
        "owner_user_id": profile.owner_user_id,
        "owner_name": snap["owner"],
        "notes": profile.notes,
        "qualification_status_id": profile.qualification_status_id,
        "qualification_name": snap["qualification"] or "Not Reviewed",
        "research_status_id": profile.research_status_id,
        "research_name": snap["research"] or "Not Started",
        "potential_name": snap["priority"] or "Not Assessed",
        "target_market": profile.target_market,
        "capabilities": profile.capabilities,
        "areas_of_interest": profile.areas_of_interest,
        "competitor_notes": profile.competitor_notes,
        "last_researched_on": profile.last_researched_on,
        "next_review_on": profile.next_review_on,
        "profile_status": "created",
        "created_at": profile.created_at,
        "updated_at": profile.updated_at,
    }
    return body


def _validate_values(db: Session, data: dict) -> None:
    if "account_type_id" in data and data["account_type_id"] is not None:
        _require_active(db, SalesAccountType, data["account_type_id"], "Account type")
    if "relationship_status_id" in data and data["relationship_status_id"] is not None:
        _require_active(db, SalesRelationshipStatus, data["relationship_status_id"], "Relationship status")
    if "priority_id" in data and data["priority_id"] is not None:
        _require_active(db, SalesPriority, data["priority_id"], "Priority")
    if "qualification_status_id" in data and data["qualification_status_id"] is not None:
        _require_active(db, SalesQualificationStatus, data["qualification_status_id"], "Qualification")
    if "research_status_id" in data and data["research_status_id"] is not None:
        _require_active(db, SalesResearchStatus, data["research_status_id"], "Research status")
    if "owner_user_id" in data and data["owner_user_id"] is not None:
        owner = db.get(User, data["owner_user_id"])
        if owner is None:
            raise ProTrackValidationError("Sales owner was not found")
        if (
            not owner.is_active
            or owner.is_deleted
            or owner.is_archived
            or owner.user_type != UserType.employee
        ):
            raise ProTrackValidationError("Sales owner must be an active employee")


def _require_active(db: Session, model, record_id, label: str) -> None:
    row = db.get(model, record_id)
    if row is None or not row.is_active:
        raise ProTrackValidationError(f"{label} is not an active option")


def _lookup_model(kind: str):
    model = LOOKUP_MODELS.get(kind)
    if model is None:
        raise ProTrackValidationError("Unknown sales classification", status_code=404)
    return model


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return (slug or "value")[:50]


def _person_name(user: User | None) -> str | None:
    if user is None:
        return None
    return f"{user.first_name} {user.last_name}".strip()


def _load_names(db: Session, profile: CustomerSalesProfile) -> None:
    if profile.account_type_id and profile.account_type is None:
        profile.account_type = db.get(SalesAccountType, profile.account_type_id)
    if profile.relationship_status_id and profile.relationship_status is None:
        profile.relationship_status = db.get(SalesRelationshipStatus, profile.relationship_status_id)
    if profile.priority_id and profile.priority is None:
        profile.priority = db.get(SalesPriority, profile.priority_id)
    if profile.qualification_status_id and profile.qualification_status is None:
        profile.qualification_status = db.get(SalesQualificationStatus, profile.qualification_status_id)
    if profile.research_status_id and profile.research_status is None:
        profile.research_status = db.get(SalesResearchStatus, profile.research_status_id)
    if profile.owner_user_id and profile.owner is None:
        profile.owner = db.get(User, profile.owner_user_id)


def _profile_names(profile: CustomerSalesProfile) -> dict:
    return {
        "account_type": profile.account_type.name if profile.account_type else None,
        "relationship_status": profile.relationship_status.name if profile.relationship_status else None,
        "priority": profile.priority.name if profile.priority else None,
        "qualification": profile.qualification_status.name if profile.qualification_status else None,
        "research": profile.research_status.name if profile.research_status else None,
        "owner": _person_name(profile.owner),
    }


def _profile_snapshot(profile: CustomerSalesProfile) -> dict:
    names = _profile_names(profile)
    return {
        "account_type_id": str(profile.account_type_id) if profile.account_type_id else None,
        "account_type": names["account_type"],
        "relationship_status_id": str(profile.relationship_status_id) if profile.relationship_status_id else None,
        "relationship_status": names["relationship_status"],
        "priority_id": str(profile.priority_id) if profile.priority_id else None,
        "priority": names["priority"],
        "qualification": names["qualification"],
        "research": names["research"],
        "owner_user_id": str(profile.owner_user_id) if profile.owner_user_id else None,
        "owner": names["owner"],
        "notes": profile.notes,
        "target_market": profile.target_market,
        "capabilities": profile.capabilities,
        "areas_of_interest": profile.areas_of_interest,
        "competitor_notes": profile.competitor_notes,
        "last_researched_on": profile.last_researched_on.isoformat() if profile.last_researched_on else None,
        "next_review_on": profile.next_review_on.isoformat() if profile.next_review_on else None,
    }


def _diff(before: dict, after: dict) -> list[dict]:
    fields = (
        ("account_type", "Account type"),
        ("relationship_status", "Relationship status"),
        ("owner", "Sales owner"),
        ("priority", "Priority"),
        ("qualification", "Qualification"),
        ("research", "Research status"),
        ("notes", "Sales notes"),
        ("target_market", "Target market"),
        ("capabilities", "Capabilities"),
        ("areas_of_interest", "Areas of interest"),
        ("competitor_notes", "Competitor information"),
        ("last_researched_on", "Last researched"),
        ("next_review_on", "Next review"),
    )
    changes = []
    for key, label in fields:
        if before.get(key) != after.get(key):
            changes.append({"field": key, "label": label, "previous": before.get(key), "new": after.get(key)})
    return changes


def _apply_profile_fields(profile: CustomerSalesProfile, data: dict) -> None:
    fields = (
        "account_type_id",
        "relationship_status_id",
        "priority_id",
        "owner_user_id",
        "notes",
        "qualification_status_id",
        "research_status_id",
        "target_market",
        "capabilities",
        "areas_of_interest",
        "competitor_notes",
        "last_researched_on",
        "next_review_on",
    )
    for field in fields:
        if field in data:
            setattr(profile, field, data[field])


def _activity_marks(db: Session, customer_ids: list[uuid.UUID]) -> dict:
    if not customer_ids:
        return {}
    open_follow = case(
        (
            and_(
                SalesAccountActivity.completed_at.is_(None),
                SalesAccountActivity.follow_up_on.is_not(None),
            ),
            SalesAccountActivity.follow_up_on,
        ),
        else_=None,
    )
    rows = db.execute(
        select(
            SalesAccountActivity.customer_id,
            func.max(SalesAccountActivity.activity_on),
            func.min(open_follow),
        )
        .where(SalesAccountActivity.customer_id.in_(customer_ids))
        .group_by(SalesAccountActivity.customer_id)
    ).all()
    return {
        customer_id: {"last_activity_on": last_on, "next_follow_up_on": follow_on}
        for customer_id, last_on, follow_on in rows
    }


def _lookup_snapshot(row) -> dict:
    return {"id": str(row.id), "code": row.code, "name": row.name, "is_active": row.is_active}


def _log_lookup(db: Session, user: User, row, before, after, event: str) -> None:
    log_activity(
        db,
        user=user,
        entity_type=EntityType.settings,
        entity_id=row.id,
        action=ActivityAction.settings_updated,
        old_value=None if before is None else {"event": event, **before},
        new_value={"event": event, **after},
        module="sales",
        commit=False,
    )
