"""Saved account views and confirmed bulk field updates.

Built-in queues are returned from code. A bulk change updates one field and records the previous value.
"""

from __future__ import annotations

import json
import uuid
from collections import Counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.crud.customer import customer as customer_crud
from app.models.enums import ActivityAction, EntityType, UserType
from app.models.models import Customer, User
from app.models.sales import (
    CustomerSalesProfile,
    SalesBulkOperation,
    SalesBulkOperationItem,
    SalesPriority,
    SalesQualificationStatus,
    SalesResearchStatus,
    SalesSavedView,
)
from app.services.activity_service import log_activity
from app.services.sales_profile_service import ensure_sales_lookups

PRESETS = (
    {"key": "all", "name": "All Accounts", "filters": {}, "sort": "name"},
    {"key": "not_reviewed", "name": "Not Reviewed", "filters": {"sales_qualification": "unreviewed"}, "sort": "name"},
    {"key": "unassigned", "name": "Unassigned", "filters": {"sales_owner_scope": "unassigned"}, "sort": "name"},
    {"key": "high_potential", "name": "High Potential", "filters": {"sales_potential": "high"}, "sort": "name"},
    {"key": "qualified", "name": "Qualified", "filters": {"sales_qualification": "qualified"}, "sort": "name"},
    {"key": "researching", "name": "Research in Progress", "filters": {"sales_research": "in_progress"}, "sort": "name"},
    {"key": "needs_review", "name": "Needs Review", "filters": {"sales_research": "needs_review"}, "sort": "name"},
    {"key": "follow_ups_due", "name": "Follow-ups Due", "filters": {"follow_up": "today"}, "sort": "follow_up"},
    {"key": "overdue", "name": "Overdue Follow-ups", "filters": {"follow_up": "overdue"}, "sort": "follow_up"},
    {"key": "assigned_to_me", "name": "Accounts Assigned to Me", "filters": {"sales_owner_user_id": "me"}, "sort": "name"},
)

_ACTIONS = {
    "assign_owner": "owner",
    "qualification": "qualification",
    "research": "research",
    "potential": "potential",
}
_FILTER_KEYS = {
    "search",
    "country",
    "sales_account_type_id",
    "sales_relationship_status_id",
    "sales_owner_user_id",
    "sales_priority_id",
    "sales_qualification",
    "sales_research",
    "sales_potential",
    "sales_owner_scope",
    "follow_up",
    "data_quality",
}


def list_views(db: Session, user: User, surface: str = "accounts") -> dict:
    stmt = select(SalesSavedView).where((SalesSavedView.owner_user_id == user.id) | (SalesSavedView.visibility == "shared"))
    if surface == "work_queue":
        stmt = stmt.where(SalesSavedView.surface == "work_queue")
        presets = []
    else:
        stmt = stmt.where(SalesSavedView.surface != "work_queue")
        presets = list(PRESETS)
    rows = db.scalars(stmt.order_by(SalesSavedView.name)).all()
    return {"presets": presets, "views": [_view_payload(row) for row in rows]}


def create_view(db: Session, user: User, data: dict) -> dict:
    shared = bool(data.get("shared"))
    surface = str(data.get("surface") or "accounts")[:20]
    filters = data.get("filters") or {}
    if surface == "work_queue":
        allowed = {"queue", "customer_id", "contact_id", "country", "qualification", "potential", "role_id", "relationship", "owner_user_id", "priority"}
        filters = {key: value for key, value in filters.items() if key in allowed and value not in (None, "")}
    else:
        filters = _clean_filters(filters)
        surface = "accounts"
    row = SalesSavedView(
        name=_name(data.get("name")),
        description=(data.get("description") or "").strip() or None,
        filters_json=json.dumps(filters),
        sort=str(data.get("sort") or "")[:40],
        visibility="shared" if shared else "personal",
        surface=surface,
        owner_user_id=user.id,
    )
    _reject_duplicate(db, row)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _view_payload(row)


def update_view(db: Session, user: User, view_id: uuid.UUID, data: dict, *, can_manage_shared: bool) -> dict:
    row = _editable(db, user, view_id, can_manage_shared)
    if "name" in data and data["name"] is not None:
        row.name = _name(data["name"])
    if "description" in data:
        row.description = (data.get("description") or "").strip() or None
    if "filters" in data and data["filters"] is not None:
        row.filters_json = json.dumps(_clean_filters(data["filters"]))
    if "sort" in data and data["sort"] is not None:
        row.sort = str(data["sort"])[:40]
    if "shared" in data and data["shared"] is not None:
        row.visibility = "shared" if data["shared"] else "personal"
    _reject_duplicate(db, row)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _view_payload(row)


def delete_view(db: Session, user: User, view_id: uuid.UUID, *, can_manage_shared: bool) -> None:
    row = _editable(db, user, view_id, can_manage_shared)
    db.delete(row)
    db.commit()


def duplicate_view(db: Session, user: User, view_id: uuid.UUID) -> dict:
    source = db.get(SalesSavedView, view_id)
    if source is None or (source.visibility != "shared" and source.owner_user_id != user.id):
        raise ProTrackValidationError("Saved view not found", status_code=404)
    return create_view(
        db,
        user,
        {
            "name": f"{source.name} copy"[:120],
            "description": source.description,
            "filters": json.loads(source.filters_json or "{}"),
            "sort": source.sort,
            "shared": False,
            "surface": source.surface,
        },
    )


def preview_bulk(db: Session, data: dict) -> dict:
    ensure_sales_lookups(db)
    customers = _scope(db, data)
    action = _action(data.get("action"))
    label = _target_label(db, action, data.get("value"))
    owners = Counter()
    for customer in customers:
        profile = db.get(CustomerSalesProfile, customer.id)
        owners[_owner_name(db, profile)] += 1
    return {
        "count": len(customers),
        "action": action,
        "new_value": label,
        "owners": [{"name": name, "count": count} for name, count in sorted(owners.items())],
        "replaces_existing": sum(count for name, count in owners.items() if action == "assign_owner" and name != "Unassigned"),
    }


def apply_bulk(db: Session, user: User, data: dict) -> dict:
    ensure_sales_lookups(db)
    customers = _scope(db, data)
    action = _action(data.get("action"))
    target_id, label = _target(db, action, data.get("value"))
    operation = SalesBulkOperation(
        actor_id=user.id,
        operation=action,
        target_value=label,
        selected_count=len(customers),
        affected_count=0,
        failed_count=0,
        status="COMPLETED",
    )
    db.add(operation)
    db.flush()
    changed = 0
    for customer in customers:
        previous, updated = _apply_one(db, user, customer, action, target_id, label)
        if updated:
            changed += 1
        db.add(
            SalesBulkOperationItem(
                operation_id=operation.id,
                customer_id=customer.id,
                account_code=(customer.code or "")[:20],
                previous_value=previous[:200],
                new_value=label[:200],
                outcome="UPDATED" if updated else "UNCHANGED",
            )
        )
    operation.affected_count = changed
    log_activity(
        db,
        user=user,
        entity_type=EntityType.settings,
        entity_id=operation.id,
        action=ActivityAction.settings_updated,
        old_value=None,
        new_value={
            "event": "sales_bulk_operation",
            "operation": action,
            "selected": len(customers),
            "affected": changed,
            "new_value": label,
        },
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(operation)
    return _operation_payload(operation)


def assign_account_owners(db: Session, user: User, pairs: list[tuple[Customer, uuid.UUID, str]], *, batch_name: str, method: str) -> dict:
    """Assign each account to its own owner in one transaction. pairs are (customer, owner id, owner name)."""
    operation = SalesBulkOperation(
        actor_id=user.id,
        operation="allocation",
        target_value=(batch_name or method)[:200],
        batch_name=(batch_name or "")[:120] or None,
        allocation_method=method[:40],
        selected_count=len(pairs),
        affected_count=0,
        failed_count=0,
        status="COMPLETED",
    )
    db.add(operation)
    db.flush()
    changed = 0
    owners = set()
    for customer, owner_id, owner_name in pairs:
        previous, updated = _apply_one(db, user, customer, "assign_owner", owner_id, owner_name)
        if updated:
            changed += 1
        owners.add(owner_name)
        db.add(
            SalesBulkOperationItem(
                operation_id=operation.id,
                customer_id=customer.id,
                account_code=(customer.code or "")[:20],
                previous_value=previous[:200],
                new_value=owner_name[:200],
                outcome="UPDATED" if updated else "UNCHANGED",
            )
        )
    operation.affected_count = changed
    log_activity(
        db,
        user=user,
        entity_type=EntityType.settings,
        entity_id=operation.id,
        action=ActivityAction.settings_updated,
        old_value=None,
        new_value={
            "event": "sales_allocation",
            "method": method,
            "batch_name": batch_name,
            "selected": len(pairs),
            "affected": changed,
            "owners": sorted(owners),
        },
        module="sales",
        commit=False,
    )
    db.commit()
    db.refresh(operation)
    return _operation_payload(operation)


def history(db: Session) -> list[dict]:
    rows = db.scalars(select(SalesBulkOperation).order_by(SalesBulkOperation.created_at.desc()).limit(50)).all()
    return [_operation_payload(row) for row in rows]


def _apply_one(db, user, customer, action, target_id, label) -> tuple[str, bool]:
    profile = db.get(CustomerSalesProfile, customer.id)
    if action == "assign_owner":
        previous = _owner_name(db, profile)
        if profile is None:
            profile = _new_profile(db, user, customer.id)
        if profile.owner_user_id == target_id:
            return previous, False
        profile.owner_user_id = target_id
    elif action == "qualification":
        previous = profile.qualification_status.name if profile and profile.qualification_status else "Not Reviewed"
        if profile is None:
            profile = _new_profile(db, user, customer.id)
        if profile.qualification_status_id == target_id:
            return previous, False
        profile.qualification_status_id = target_id
    elif action == "research":
        previous = profile.research_status.name if profile and profile.research_status else "Not Started"
        if profile is None:
            profile = _new_profile(db, user, customer.id)
        if profile.research_status_id == target_id:
            return previous, False
        profile.research_status_id = target_id
    else:
        previous = profile.priority.name if profile and profile.priority else "Not Assessed"
        if profile is None:
            profile = _new_profile(db, user, customer.id)
        if profile.priority_id == target_id:
            return previous, False
        profile.priority_id = target_id
    profile.updated_by_id = user.id
    db.add(profile)
    return previous, True


def _new_profile(db, user, customer_id):
    profile = CustomerSalesProfile(customer_id=customer_id, created_by_id=user.id, updated_by_id=user.id)
    db.add(profile)
    db.flush()
    return profile


def _scope(db: Session, data: dict) -> list[Customer]:
    raw_ids = data.get("customer_ids") or []
    filters = data.get("filters")
    if raw_ids and filters:
        raise ProTrackValidationError("Choose either selected accounts or a saved filter, not both")
    if raw_ids:
        parsed = []
        seen = set()
        for value in raw_ids:
            try:
                parsed_id = uuid.UUID(str(value))
            except ValueError as exc:
                raise ProTrackValidationError("An account ID is not valid") from exc
            if parsed_id in seen:
                raise ProTrackValidationError("The selection contains a duplicate account")
            seen.add(parsed_id)
            parsed.append(parsed_id)
        found = list(db.scalars(select(Customer).where(Customer.id.in_(parsed))).all())
        if len(found) != len(parsed):
            raise ProTrackValidationError("An account in the selection was not found", status_code=404)
        order = {item: index for index, item in enumerate(parsed)}
        return sorted(found, key=lambda row: order[row.id])
    if not isinstance(filters, dict):
        raise ProTrackValidationError("Select at least one account")
    cleaned = _clean_filters(filters)
    rows = customer_crud.get_multi(db, skip=0, limit=5001, filters=cleaned, sort=str(data.get("sort") or "name"))
    if not rows:
        raise ProTrackValidationError("No accounts match the current filters")
    if len(rows) > 5000:
        raise ProTrackValidationError("The matching account set is too large for one change")
    return rows


def _target(db: Session, action: str, value) -> tuple[uuid.UUID | None, str]:
    text = str(value or "").strip()
    if action == "assign_owner":
        try:
            owner_id = uuid.UUID(text)
        except ValueError as exc:
            raise ProTrackValidationError("Choose a Sales owner") from exc
        owner = db.get(User, owner_id)
        if owner is None or not owner.is_active or owner.is_deleted or owner.is_archived or owner.user_type != UserType.employee:
            raise ProTrackValidationError("Sales owner must be an active employee")
        return owner.id, f"{owner.first_name} {owner.last_name}".strip()
    blanks = {"qualification": ("unreviewed", "Not Reviewed"), "research": ("not_started", "Not Started"), "potential": ("not_assessed", "Not Assessed")}
    model = {"qualification": SalesQualificationStatus, "research": SalesResearchStatus, "potential": SalesPriority}[action]
    blank_code, blank_label = blanks[action]
    if text in {blank_code, blank_label}:
        return None, blank_label
    row = None
    try:
        row = db.get(model, uuid.UUID(text))
    except ValueError:
        row = db.scalar(select(model).where(model.code == text))
    if row is None or not row.is_active:
        raise ProTrackValidationError("Choose an active option")
    return row.id, row.name


def _target_label(db: Session, action: str, value) -> str:
    _target_id, label = _target(db, action, value)
    return label


def _action(value) -> str:
    action = str(value or "")
    if action not in _ACTIONS:
        raise ProTrackValidationError("Choose a supported bulk action")
    return action


def _clean_filters(raw: dict) -> dict:
    cleaned = {}
    for key, value in raw.items():
        if key not in _FILTER_KEYS or value in (None, "", "me"):
            continue
        cleaned[key] = value
    return cleaned


def _name(value) -> str:
    cleaned = str(value or "").strip()
    if not cleaned:
        raise ProTrackValidationError("A view name is required")
    return cleaned[:120]


def _reject_duplicate(db: Session, row: SalesSavedView) -> None:
    existing = db.scalar(
        select(SalesSavedView).where(
            SalesSavedView.owner_user_id == row.owner_user_id,
            SalesSavedView.name == row.name,
            SalesSavedView.id != row.id,
        )
    )
    if existing is not None:
        raise ProTrackValidationError("You already have a view with that name", status_code=409)
    if row.visibility == "shared":
        shared = db.scalar(
            select(SalesSavedView).where(
                SalesSavedView.visibility == "shared",
                SalesSavedView.name == row.name,
                SalesSavedView.id != row.id,
            )
        )
        if shared is not None:
            raise ProTrackValidationError("A shared view already uses that name", status_code=409)


def _editable(db, user, view_id, can_manage_shared) -> SalesSavedView:
    row = db.get(SalesSavedView, view_id)
    if row is None:
        raise ProTrackValidationError("Saved view not found", status_code=404)
    if row.visibility == "shared":
        if row.owner_user_id != user.id and not can_manage_shared:
            raise ProTrackValidationError("You cannot change this shared view", status_code=403)
        return row
    if row.owner_user_id != user.id:
        raise ProTrackValidationError("Saved view not found", status_code=404)
    return row


def _owner_name(db, profile) -> str:
    if profile is None or profile.owner_user_id is None:
        return "Unassigned"
    owner = profile.owner or db.get(User, profile.owner_user_id)
    if owner is None:
        return "Unassigned"
    return f"{owner.first_name} {owner.last_name}".strip()


def _view_payload(row: SalesSavedView) -> dict:
    return {
        "id": row.id,
        "name": row.name,
        "description": row.description,
        "filters": json.loads(row.filters_json or "{}"),
        "sort": row.sort,
        "visibility": row.visibility,
        "owner_user_id": row.owner_user_id,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


def _operation_payload(row: SalesBulkOperation) -> dict:
    return {
        "id": row.id,
        "actor_id": row.actor_id,
        "operation": row.operation,
        "target_value": row.target_value,
        "selected_count": row.selected_count,
        "affected_count": row.affected_count,
        "failed_count": row.failed_count,
        "status": row.status,
        "created_at": row.created_at,
        "batch_name": row.batch_name,
        "allocation_method": row.allocation_method,
    }
