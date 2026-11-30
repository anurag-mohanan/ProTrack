"""Portfolio counts and confirmed multi-owner allocation.

Allocation never writes until the caller submits an explicit assignment list.
Targets are planning figures. An unset target stays unset.
"""

from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.models.enums import UserType
from app.models.models import Customer, User
from app.models.sales import (
    CustomerSalesProfile,
    SalesAccountActivity,
    SalesOwnerAllocationTarget,
)
from app.services.sales_profile_service import ensure_sales_lookups, owner_candidates
from app.services.sales_queue_service import _owner_name, _scope, assign_account_owners

_METHODS = {"manual", "balanced", "workload", "criteria"}
_CRITERIA = {"country", "account_type", "relationship"}


def portfolio(db: Session) -> dict:
    ensure_sales_lookups(db)
    customers = list(db.scalars(select(Customer).order_by(Customer.name, Customer.id)).all())
    profiles = {row.customer_id: row for row in db.scalars(select(CustomerSalesProfile)).all()}
    targets = {row.user_id: row for row in db.scalars(select(SalesOwnerAllocationTarget)).all()}
    follow_ups = _open_follow_ups(db)
    active = owner_candidates(db)
    people = {person.id: person for person in active}
    for profile in profiles.values():
        if profile.owner_user_id and profile.owner_user_id not in people:
            owner = db.get(User, profile.owner_user_id)
            if owner is not None:
                people[owner.id] = owner
    buckets = {person_id: _empty_owner(person, targets.get(person_id)) for person_id, person in people.items()}
    countries = Counter()
    account_types = Counter()
    qualifications = Counter()
    potentials = Counter()
    research = Counter()
    assigned = 0
    due = overdue = 0
    today = date.today()
    for customer in customers:
        profile = profiles.get(customer.id)
        country = (customer.country or "").strip() or "Not recorded"
        countries[country] += 1
        account_types[_related_name(profile, "account_type")] += 1
        qualifications[_related_name(profile, "qualification_status", "Not Reviewed")] += 1
        potentials[_related_name(profile, "priority", "Not Assessed")] += 1
        research[_related_name(profile, "research_status", "Not Started")] += 1
        owner_id = profile.owner_user_id if profile else None
        if owner_id:
            assigned += 1
        marks = follow_ups.get(customer.id, [])
        due_today = any(item == today for item in marks)
        is_overdue = any(item < today for item in marks)
        if due_today:
            due += 1
        if is_overdue:
            overdue += 1
        if owner_id and owner_id in buckets:
            _add_account(buckets[owner_id], customer, profile, country, due_today, is_overdue)
    owners = sorted(buckets.values(), key=lambda row: (-row["total"], row["name"]))
    for row in owners:
        row.pop("_countries", None)
    return {
        "total": len(customers),
        "assigned": assigned,
        "unassigned": len(customers) - assigned,
        "follow_ups_due": due,
        "overdue_follow_ups": overdue,
        "by_country": _shares(countries),
        "by_account_type": _shares(account_types),
        "by_qualification": _shares(qualifications),
        "by_potential": _shares(potentials),
        "by_research": _shares(research),
        "owners": owners,
    }


def save_target(db: Session, actor: User, user_id: uuid.UUID, data: dict) -> dict:
    owner = _active_owner(db, user_id)
    row = db.get(SalesOwnerAllocationTarget, owner.id)
    if row is None:
        row = SalesOwnerAllocationTarget(user_id=owner.id)
    if "target_account_count" in data:
        row.target_account_count = _optional_count(data.get("target_account_count"))
    if "target_initial_review" in data:
        row.target_initial_review = _optional_count(data.get("target_initial_review"))
    row.updated_by_id = actor.id
    db.add(row)
    db.commit()
    db.refresh(row)
    return _target_payload(owner, row)


def preview_allocation(db: Session, data: dict) -> dict:
    method = _method(data.get("method"))
    criteria_field = str(data.get("criteria_field") or "")
    if data.get("assignments"):
        pairs = _pairs_from_assignments(db, data["assignments"], None)
    else:
        customers = _selected_customers(db, data)
        owners = _active_owners(db, data.get("owner_ids") or [])
        pairs = _propose(db, method, customers, owners, criteria_field)
    return _preview_payload(db, method, [customer for customer, _owner in pairs], pairs, criteria_field)


def execute_allocation(db: Session, user: User, data: dict) -> dict:
    if not data.get("confirm"):
        raise ProTrackValidationError("Confirm the allocation before it is applied")
    method = _method(data.get("method"))
    customers = _selected_customers(db, data) if not data.get("assignments") else None
    pairs = _pairs_from_assignments(db, data.get("assignments") or [], customers)
    if not pairs:
        raise ProTrackValidationError("Choose at least one account to allocate")
    batch_name = str(data.get("batch_name") or "").strip()[:120]
    return assign_account_owners(
        db,
        user,
        [(customer, owner.id, _person_name(owner)) for customer, owner in pairs],
        batch_name=batch_name,
        method=method,
    )


def allocation_history(db: Session) -> list[dict]:
    from app.models.sales import SalesBulkOperation

    rows = db.scalars(
        select(SalesBulkOperation)
        .where(SalesBulkOperation.operation == "allocation")
        .order_by(SalesBulkOperation.created_at.desc())
        .limit(50)
    ).all()
    from app.models.sales import SalesBulkOperationItem

    result = []
    for row in rows:
        items = list(
            db.scalars(select(SalesBulkOperationItem).where(SalesBulkOperationItem.operation_id == row.id)).all()
        )
        owners = sorted({item.new_value for item in items if item.new_value})
        previous = sorted({item.previous_value for item in items if item.previous_value})
        result.append(
            {
                "id": row.id,
                "batch_name": row.batch_name,
                "created_at": row.created_at,
                "actor_id": row.actor_id,
                "accounts": row.selected_count,
                "affected": row.affected_count,
                "method": row.allocation_method,
                "status": row.status,
                "owners": owners,
                "previous_owners": previous,
            }
        )
    return result


def _propose(db, method, customers, owners, criteria_field):
    if not owners:
        raise ProTrackValidationError("Choose at least one Sales owner")
    ordered_accounts = sorted(customers, key=lambda row: (row.name or "", str(row.id)))
    ordered_owners = sorted(owners, key=lambda row: str(row.id))
    if method == "criteria":
        field = criteria_field if criteria_field in _CRITERIA else ""
        if not field:
            raise ProTrackValidationError("Choose country, account type, or relationship for this allocation")
        grouped = defaultdict(list)
        profiles = _profiles_for(db, ordered_accounts)
        for customer in ordered_accounts:
            grouped[_criterion(customer, profiles.get(customer.id), field)].append(customer)
        pairs = []
        for index, key in enumerate(sorted(grouped)):
            owner = ordered_owners[index % len(ordered_owners)]
            pairs.extend((customer, owner) for customer in grouped[key])
        return pairs
    if method in {"balanced", "manual"}:
        return _spread(ordered_accounts, ordered_owners)
    return _workload(db, ordered_accounts, ordered_owners)


def _spread(customers, owners):
    pairs = []
    for index, customer in enumerate(customers):
        pairs.append((customer, owners[index % len(owners)]))
    return pairs


def _workload(db, customers, owners):
    targets = {row.user_id: row.target_account_count for row in db.scalars(select(SalesOwnerAllocationTarget)).all()}
    current = Counter(
        profile.owner_user_id
        for profile in db.scalars(select(CustomerSalesProfile)).all()
        if profile.owner_user_id
    )
    gaps = {}
    for owner in owners:
        target = targets.get(owner.id)
        gaps[owner.id] = None if target is None else max(0, target - int(current.get(owner.id, 0)))
    remaining = list(customers)
    assigned = []
    while remaining and any(value not in (None, 0) for value in gaps.values()):
        moved = False
        for owner in owners:
            if not remaining or gaps[owner.id] in (None, 0):
                continue
            assigned.append((remaining.pop(0), owner))
            gaps[owner.id] -= 1
            moved = True
        if not moved:
            break
    assigned.extend(_spread(remaining, owners))
    return assigned


def _preview_payload(db, method, customers, pairs, criteria_field):
    targets = {row.user_id: row for row in db.scalars(select(SalesOwnerAllocationTarget)).all()}
    current = Counter(
        profile.owner_user_id
        for profile in db.scalars(select(CustomerSalesProfile)).all()
        if profile.owner_user_id
    )
    profiles = _profiles_for(db, customers)
    proposed = Counter()
    countries = Counter()
    account_types = Counter()
    already = 0
    reassigned = 0
    rows = []
    for customer, owner in pairs:
        profile = profiles.get(customer.id)
        current_owner = profile.owner_user_id if profile else None
        if current_owner:
            already += 1
            if current_owner != owner.id:
                reassigned += 1
        proposed[owner.id] += 1
        country = (customer.country or "").strip() or "Not recorded"
        countries[country] += 1
        account_types[_related_name(profile, "account_type")] += 1
        rows.append(
            {
                "customer_id": customer.id,
                "code": customer.code or "",
                "name": customer.name,
                "country": country,
                "account_type": _related_name(profile, "account_type"),
                "current_owner": _owner_name(db, profile),
                "owner_id": owner.id,
                "owner_name": _person_name(owner),
            }
        )
    owner_rows = []
    seen = []
    for customer, owner in pairs:
        if owner.id not in seen:
            seen.append(owner.id)
    for owner_id in seen:
        owner = next(owner for _customer, owner in pairs if owner.id == owner_id)
        target = targets.get(owner.id)
        owner_rows.append(
            {
                "user_id": owner.id,
                "name": _person_name(owner),
                "proposed": proposed[owner.id],
                "current": int(current.get(owner.id, 0)),
                "resulting": int(current.get(owner.id, 0)) + proposed[owner.id],
                "target_account_count": None if target is None else target.target_account_count,
                "target_initial_review": None if target is None else target.target_initial_review,
            }
        )
    return {
        "method": method,
        "criteria_field": criteria_field if criteria_field in _CRITERIA else None,
        "rule": _rule(method),
        "total": len(pairs),
        "unassigned": len(pairs) - already,
        "already_assigned": already,
        "reassigned": reassigned,
        "owners": owner_rows,
        "by_country": _shares(countries),
        "by_account_type": _shares(account_types),
        "assignments": rows,
    }


def _pairs_from_assignments(db, raw, scoped):
    if not isinstance(raw, list) or not raw:
        raise ProTrackValidationError("Choose an owner for each account in the allocation")
    allowed = None if scoped is None else {row.id for row in scoped}
    seen = set()
    customers = []
    owners = []
    for item in raw:
        try:
            customer_id = uuid.UUID(str(item.get("customer_id")))
            owner_id = uuid.UUID(str(item.get("owner_id")))
        except (ValueError, AttributeError) as exc:
            raise ProTrackValidationError("An account or owner in the allocation is not valid") from exc
        if customer_id in seen:
            raise ProTrackValidationError("The allocation contains a duplicate account")
        seen.add(customer_id)
        if allowed is not None and customer_id not in allowed:
            raise ProTrackValidationError("An account is outside the selected allocation")
        customer = db.get(Customer, customer_id)
        if customer is None:
            raise ProTrackValidationError("An account in the allocation was not found", status_code=404)
        customers.append(customer)
        owners.append(_active_owner(db, owner_id))
    return list(zip(customers, owners, strict=True))


def _selected_customers(db, data):
    exclude = {str(item) for item in data.get("exclude_ids") or []}
    payload = {"customer_ids": data.get("customer_ids") or [], "filters": data.get("filters")}
    if payload["customer_ids"] and payload["filters"]:
        raise ProTrackValidationError("Choose either selected accounts or a saved filter, not both")
    if not payload["customer_ids"] and not isinstance(payload["filters"], dict):
        raise ProTrackValidationError("Select the accounts to allocate")
    rows = _scope(db, payload)
    if exclude:
        rows = [row for row in rows if str(row.id) not in exclude]
    if not rows:
        raise ProTrackValidationError("No accounts remain in this allocation")
    return rows


def _active_owners(db, raw_ids):
    if not raw_ids:
        raise ProTrackValidationError("Choose at least one Sales owner")
    seen = set()
    owners = []
    for value in raw_ids:
        try:
            owner_id = uuid.UUID(str(value))
        except ValueError as exc:
            raise ProTrackValidationError("Choose an active Sales owner") from exc
        if owner_id in seen:
            continue
        seen.add(owner_id)
        owners.append(_active_owner(db, owner_id))
    return owners


def _active_owner(db, user_id: uuid.UUID) -> User:
    owner = db.get(User, user_id)
    if owner is None or not owner.is_active or owner.is_deleted or owner.is_archived or owner.user_type != UserType.employee:
        raise ProTrackValidationError("Sales owner must be an active employee")
    return owner


def _profiles_for(db, customers):
    ids = [row.id for row in customers]
    if not ids:
        return {}
    return {row.customer_id: row for row in db.scalars(select(CustomerSalesProfile).where(CustomerSalesProfile.customer_id.in_(ids))).all()}


def _criterion(customer, profile, field):
    if field == "country":
        return (customer.country or "").strip() or "Not recorded"
    if field == "account_type":
        return _related_name(profile, "account_type")
    return _related_name(profile, "relationship_status", "Not recorded")


def _open_follow_ups(db):
    rows = db.scalars(
        select(SalesAccountActivity).where(
            SalesAccountActivity.completed_at.is_(None),
            SalesAccountActivity.follow_up_on.is_not(None),
        )
    ).all()
    grouped = defaultdict(list)
    for row in rows:
        grouped[row.customer_id].append(row.follow_up_on)
    return grouped


def _empty_owner(person, target):
    return {
        "user_id": person.id,
        "name": _person_name(person),
        "active": bool(person.is_active and not person.is_deleted and not person.is_archived),
        "total": 0,
        "not_reviewed": 0,
        "researching": 0,
        "qualified": 0,
        "high_potential": 0,
        "potential": 0,
        "research_completed": 0,
        "follow_ups_due": 0,
        "overdue_follow_ups": 0,
        "countries": [],
        "target_account_count": None if target is None else target.target_account_count,
        "target_initial_review": None if target is None else target.target_initial_review,
        "_countries": Counter(),
    }


def _add_account(bucket, customer, profile, country, due_today, is_overdue):
    bucket["total"] += 1
    qualification = _related_name(profile, "qualification_status", "Not Reviewed")
    research = _related_name(profile, "research_status", "Not Started")
    potential = _related_name(profile, "priority", "Not Assessed")
    if qualification == "Not Reviewed":
        bucket["not_reviewed"] += 1
    if qualification == "Researching":
        bucket["researching"] += 1
    if qualification == "Qualified":
        bucket["qualified"] += 1
    if qualification == "Potential":
        bucket["potential"] += 1
    if potential == "High":
        bucket["high_potential"] += 1
    if research == "Research Completed":
        bucket["research_completed"] += 1
    if due_today:
        bucket["follow_ups_due"] += 1
    if is_overdue:
        bucket["overdue_follow_ups"] += 1
    bucket["_countries"][country] += 1
    bucket["countries"] = [{"name": name, "count": count} for name, count in bucket["_countries"].most_common(5)]


def _related_name(profile, attribute, blank="Not recorded"):
    related = getattr(profile, attribute, None) if profile is not None else None
    return related.name if related is not None and related.name else blank


def _shares(counter):
    return [{"name": name, "count": count} for name, count in sorted(counter.items(), key=lambda item: (-item[1], item[0]))]


def _person_name(person: User) -> str:
    return f"{person.first_name} {person.last_name}".strip()


def _target_payload(owner, row):
    return {
        "user_id": owner.id,
        "name": _person_name(owner),
        "target_account_count": row.target_account_count,
        "target_initial_review": row.target_initial_review,
    }


def _optional_count(value):
    if value in (None, ""):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ProTrackValidationError("An allocation target must be a whole number") from exc
    if number < 0:
        raise ProTrackValidationError("An allocation target cannot be negative")
    return number


def _method(value) -> str:
    method = str(value or "")
    if method not in _METHODS:
        raise ProTrackValidationError("Choose an allocation method")
    return method


def _rule(method: str) -> str:
    if method == "balanced":
        return "Accounts are distributed in name order. Each selected owner receives the next account, and any remainder goes to the first owners in identifier order."
    if method == "workload":
        return "Owners with a target are filled up to that target minus their current portfolio. Accounts still remaining are then distributed evenly. An unset target is not treated as zero."
    if method == "criteria":
        return "Accounts that share the selected value stay together. Each group is given to the next selected owner. No region or industry is created where the account has no value."
    return "Accounts start distributed evenly. Change or remove any row before confirming. The confirmed list is what gets assigned."
