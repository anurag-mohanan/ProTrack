"""Sales contacts on existing accounts. Creating a contact does not qualify or contact anyone."""

from __future__ import annotations

import re
import uuid
from datetime import date, timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.models.enums import ActivityAction, EntityType, UserType
from app.models.models import Customer, User
from app.models.sales import (
    CustomerSalesProfile,
    SalesAccountActivity,
    SalesBulkOperation,
    SalesBulkOperationItem,
    SalesContact,
    SalesContactInfluence,
    SalesContactNote,
    SalesContactRelationship,
    SalesContactRole,
    SalesContactRoleLink,
)
from app.services.activity_service import log_activity
from app.services.sales_profile_service import owner_candidates
from app.services.sales_work_service import add_activity

ROLES = (
    ("decision_maker", "Decision Maker"),
    ("technical_decision_maker", "Technical Decision Maker"),
    ("influencer", "Influencer"),
    ("buyer", "Buyer"),
    ("engineering_contact", "Engineering Contact"),
    ("tooling_contact", "Tooling Contact"),
    ("program_contact", "Program Contact"),
    ("quality_contact", "Quality Contact"),
    ("manufacturing_contact", "Manufacturing Contact"),
    ("gatekeeper", "Gatekeeper"),
    ("executive", "Executive"),
    ("other", "Other"),
)
INFLUENCE = (
    ("decision_maker", "Decision Maker"),
    ("strong_influencer", "Strong Influencer"),
    ("influencer", "Influencer"),
    ("operational_contact", "Operational Contact"),
    ("unknown", "Unknown"),
)
RELATIONSHIPS = (
    ("not_contacted", "Not Contacted"),
    ("identified", "Identified"),
    ("contacted", "Contacted"),
    ("engaged", "Engaged"),
    ("active_relationship", "Active Relationship"),
    ("inactive", "Inactive"),
    ("unresponsive", "Unresponsive"),
    ("not_relevant", "Not Relevant"),
)
SOURCES = {"company_website", "linkedin", "existing_customer", "trade_show", "referral", "email", "phone", "web_research", "other"}
VERIFICATION = {"not_verified", "verified", "needs_updating"}
_PHONE_DIGITS = re.compile(r"\D+")


def ensure_contact_lookups(db: Session) -> None:
    _seed(db, SalesContactRole, ROLES)
    _seed(db, SalesContactInfluence, INFLUENCE)
    _seed(db, SalesContactRelationship, RELATIONSHIPS)
    db.flush()


def lookups(db: Session) -> dict:
    ensure_contact_lookups(db)
    db.commit()
    return {
        "roles": _options(db, SalesContactRole),
        "influences": _options(db, SalesContactInfluence),
        "relationships": _options(db, SalesContactRelationship),
        "sources": sorted(SOURCES),
        "verification_statuses": sorted(VERIFICATION),
    }


def list_contacts(db: Session, *, page: int, page_size: int, search: str, filters: dict, sort: str) -> dict:
    ensure_contact_lookups(db)
    stmt = select(SalesContact)
    stmt = _filter(db, stmt, search, filters)
    total = int(db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0)
    stmt = _sort(stmt, sort)
    rows = list(db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all())
    return {"items": [_summary(db, row) for row in rows], "total": total, "page": page, "page_size": page_size}


def get_contact(db: Session, contact_id: uuid.UUID) -> dict:
    return _detail(db, _contact(db, contact_id))


def account_contacts(db: Session, customer_id: uuid.UUID) -> list[dict]:
    _customer(db, customer_id)
    rows = db.scalars(select(SalesContact).where(SalesContact.customer_id == customer_id).order_by(SalesContact.first_name, SalesContact.last_name)).all()
    return [_summary(db, row) for row in rows]


def check_duplicates(db: Session, data: dict, exclude_id: uuid.UUID | None = None) -> list[dict]:
    customer = _customer(db, _uuid(data.get("customer_id"), "Choose an account"))
    return _duplicates(db, customer.id, data, exclude_id)


def create_contact(db: Session, data: dict, user: User) -> dict:
    ensure_contact_lookups(db)
    customer = _customer(db, _uuid(data.get("customer_id"), "Choose an account"))
    first = str(data.get("first_name") or "").strip()
    if not first:
        raise ProTrackValidationError("A first name or known name is required")
    warnings = _duplicates(db, customer.id, data, None)
    row = SalesContact(
        customer_id=customer.id,
        first_name=first[:100],
        last_name=str(data.get("last_name") or "").strip()[:100],
        recorded_on=data.get("recorded_on") or date.today(),
        verification_status="not_verified",
        created_by_id=user.id,
        updated_by_id=user.id,
    )
    _apply(db, row, data, user)
    db.add(row)
    db.flush()
    _set_roles(db, row, data.get("role_ids"))
    log_activity(db, user=user, entity_type=EntityType.customer, entity_id=customer.id, action=ActivityAction.customer_updated, old_value=None, new_value={"event": "sales_contact_created", "contact_id": str(row.id)}, module="sales", commit=False)
    db.commit()
    db.refresh(row)
    payload = _detail(db, row)
    payload["duplicate_warnings"] = warnings
    return payload


def update_contact(db: Session, contact_id: uuid.UUID, data: dict, user: User) -> dict:
    ensure_contact_lookups(db)
    row = _contact(db, contact_id)
    if "first_name" in data and not str(data.get("first_name") or "").strip():
        raise ProTrackValidationError("A first name or known name is required")
    _apply(db, row, data, user)
    row.updated_by_id = user.id
    if "role_ids" in data:
        _set_roles(db, row, data.get("role_ids"))
    db.add(row)
    db.commit()
    db.refresh(row)
    return _detail(db, row)


def add_note(db: Session, contact_id: uuid.UUID, body: str, user: User) -> dict:
    row = _contact(db, contact_id)
    text = str(body or "").strip()
    if not text:
        raise ProTrackValidationError("A note is required")
    note = SalesContactNote(contact_id=row.id, customer_id=row.customer_id, author_id=user.id, body=text)
    db.add(note)
    db.commit()
    db.refresh(note)
    author = db.get(User, user.id)
    return {"id": note.id, "contact_id": row.id, "customer_id": row.customer_id, "author_name": f"{author.first_name} {author.last_name}".strip(), "body": note.body, "created_at": note.created_at}


def list_notes(db: Session, contact_id: uuid.UUID) -> list[dict]:
    row = _contact(db, contact_id)
    notes = db.scalars(select(SalesContactNote).where(SalesContactNote.contact_id == row.id).order_by(SalesContactNote.created_at.desc())).all()
    result = []
    for note in notes:
        author = db.get(User, note.author_id)
        result.append({"id": note.id, "contact_id": row.id, "customer_id": row.customer_id, "author_name": f"{author.first_name} {author.last_name}".strip() if author else "", "body": note.body, "created_at": note.created_at})
    return result


def add_contact_activity(db: Session, contact_id: uuid.UUID, data: dict, user: User) -> dict:
    row = _contact(db, contact_id)
    payload = dict(data)
    payload["contact_id"] = row.id
    return add_activity(db, row.customer_id, payload, user)


def contact_activities(db: Session, contact_id: uuid.UUID) -> list[dict]:
    from app.services.sales_work_service import _activity_payload

    row = _contact(db, contact_id)
    rows = db.scalars(select(SalesAccountActivity).where(SalesAccountActivity.contact_id == row.id).order_by(SalesAccountActivity.activity_on.desc())).all()
    return [_activity_payload(db, item) for item in rows]


def bulk_update(db: Session, user: User, data: dict) -> dict:
    ensure_contact_lookups(db)
    action = str(data.get("action") or "")
    if action not in {"owner", "relationship", "verification"}:
        raise ProTrackValidationError("Choose a supported contact update")
    ids = []
    seen = set()
    for value in data.get("contact_ids") or []:
        parsed = _uuid(value, "A contact ID is not valid")
        if parsed in seen:
            raise ProTrackValidationError("The selection contains a duplicate contact")
        seen.add(parsed)
        ids.append(parsed)
    if not ids:
        raise ProTrackValidationError("Select at least one contact")
    found = list(db.scalars(select(SalesContact).where(SalesContact.id.in_(ids))).all())
    if len(found) != len(ids):
        raise ProTrackValidationError("A contact in the selection was not found", status_code=404)
    label, apply_change = _bulk_change(db, action, data.get("value"))
    operation = SalesBulkOperation(actor_id=user.id, operation=f"contact_{action}", target_value=label[:200], selected_count=len(found), affected_count=0, failed_count=0, status="COMPLETED")
    db.add(operation)
    db.flush()
    changed = 0
    for row in found:
        previous, updated = apply_change(row)
        if updated:
            changed += 1
            row.updated_by_id = user.id
            db.add(row)
        db.add(SalesBulkOperationItem(operation_id=operation.id, customer_id=row.customer_id, contact_id=row.id, account_code=(row.customer.code or "")[:20] if row.customer else "", previous_value=previous[:200], new_value=label[:200], outcome="UPDATED" if updated else "UNCHANGED"))
    operation.affected_count = changed
    log_activity(db, user=user, entity_type=EntityType.settings, entity_id=operation.id, action=ActivityAction.settings_updated, old_value=None, new_value={"event": "sales_contact_bulk", "action": action, "selected": len(found), "affected": changed}, module="sales", commit=False)
    db.commit()
    return {"id": operation.id, "operation": operation.operation, "target_value": label, "selected_count": len(found), "affected_count": changed, "status": operation.status}


def summary(db: Session) -> dict:
    ensure_contact_lookups(db)
    total = int(db.scalar(select(func.count()).select_from(SalesContact)) or 0)
    today = date.today()
    recent_since = today - timedelta(days=30)
    relationships = []
    for row in db.scalars(select(SalesContactRelationship).order_by(SalesContactRelationship.sort_order)).all():
        count = int(db.scalar(select(func.count()).select_from(SalesContact).where(SalesContact.relationship_status_id == row.id)) or 0)
        relationships.append({"code": row.code, "name": row.name, "count": count})
    roles = []
    for row in db.scalars(select(SalesContactRole).order_by(SalesContactRole.sort_order)).all():
        count = int(db.scalar(select(func.count()).select_from(SalesContactRoleLink).where(SalesContactRoleLink.role_id == row.id)) or 0)
        if count:
            roles.append({"code": row.code, "name": row.name, "count": count})
    influence_ids = {row.code: row.id for row in db.scalars(select(SalesContactInfluence)).all()}
    owners = []
    for person in owner_candidates(db):
        count = int(db.scalar(select(func.count()).select_from(SalesContact).where(SalesContact.owner_user_id == person.id)) or 0)
        if count:
            owners.append({"user_id": person.id, "name": f"{person.first_name} {person.last_name}".strip(), "count": count})
    return {
        "total": total,
        "relationships": relationships,
        "roles": roles,
        "decision_makers": _influence_count(db, influence_ids.get("decision_maker")),
        "influencers": _influence_count(db, influence_ids.get("strong_influencer")) + _influence_count(db, influence_ids.get("influencer")),
        "unassigned": int(db.scalar(select(func.count()).select_from(SalesContact).where(SalesContact.owner_user_id.is_(None))) or 0),
        "not_contacted": _status_count(db, "not_contacted"),
        "contacted": _status_count(db, "contacted"),
        "upcoming_follow_ups": _follow_count(db, "upcoming"),
        "overdue_follow_ups": _follow_count(db, "overdue"),
        "added_recently": int(db.scalar(select(func.count()).select_from(SalesContact).where(SalesContact.created_at >= recent_since)) or 0),
        "owners": owners,
    }


def _apply(db, row: SalesContact, data: dict, user: User) -> None:
    for field, limit in (
        ("first_name", 100), ("last_name", 100), ("job_title", 150), ("department", 150),
        ("work_email", 255), ("alternate_email", 255), ("work_phone", 50), ("mobile_phone", 50),
        ("linkedin_url", 500), ("other_profile_url", 500), ("location", 200), ("country", 120),
        ("preferred_method", 40), ("source_reference", 500),
    ):
        if field in data:
            value = str(data.get(field) or "").strip()[:limit]
            if field in {"first_name", "last_name"}:
                setattr(row, field, value)
            else:
                setattr(row, field, value or None)
    if "work_email" in data and row.work_email:
        row.work_email = row.work_email.lower()
    if "alternate_email" in data and row.alternate_email:
        row.alternate_email = row.alternate_email.lower()
    if "source_type" in data:
        source = str(data.get("source_type") or "").strip()
        if source and source not in SOURCES:
            raise ProTrackValidationError("Choose a contact source")
        row.source_type = source or None
    if "verification_status" in data:
        status = str(data.get("verification_status") or "not_verified")
        if status not in VERIFICATION:
            raise ProTrackValidationError("Choose a verification status")
        row.verification_status = status
    if "influence_id" in data:
        row.influence_id = _lookup_id(db, SalesContactInfluence, data.get("influence_id"))
    if "relationship_status_id" in data:
        row.relationship_status_id = _lookup_id(db, SalesContactRelationship, data.get("relationship_status_id"))
    if "owner_user_id" in data:
        row.owner_user_id = _owner(db, data.get("owner_user_id"))
    if "last_contact_on" in data:
        row.last_contact_on = _as_date(data.get("last_contact_on"))
    if "recorded_on" in data and data.get("recorded_on"):
        row.recorded_on = _as_date(data.get("recorded_on"))
    if row.relationship_status_id is None:
        row.relationship_status_id = db.scalar(select(SalesContactRelationship.id).where(SalesContactRelationship.code == "not_contacted"))
    if row.influence_id is None and "influence_id" not in data:
        row.influence_id = db.scalar(select(SalesContactInfluence.id).where(SalesContactInfluence.code == "unknown"))


def _set_roles(db, row: SalesContact, role_ids) -> None:
    if role_ids is None:
        return
    db.execute(delete(SalesContactRoleLink).where(SalesContactRoleLink.contact_id == row.id))
    seen = set()
    for value in role_ids:
        role_id = _lookup_id(db, SalesContactRole, value)
        if role_id and role_id not in seen:
            seen.add(role_id)
            db.add(SalesContactRoleLink(contact_id=row.id, role_id=role_id))
    db.flush()


def _filter(db, stmt, search, filters):
    if filters.get("customer_id"):
        stmt = stmt.where(SalesContact.customer_id == _uuid(filters["customer_id"], "Choose an account"))
    if filters.get("country"):
        stmt = stmt.where(func.lower(SalesContact.country) == str(filters["country"]).strip().lower())
    if filters.get("owner_scope") == "unassigned":
        stmt = stmt.where(SalesContact.owner_user_id.is_(None))
    elif filters.get("owner_user_id"):
        stmt = stmt.where(SalesContact.owner_user_id == _uuid(filters["owner_user_id"], "Choose a contact owner"))
    if filters.get("account_owner_user_id"):
        owner_id = _uuid(filters["account_owner_user_id"], "Choose an account owner")
        stmt = stmt.where(SalesContact.customer_id.in_(select(CustomerSalesProfile.customer_id).where(CustomerSalesProfile.owner_user_id == owner_id)))
    if filters.get("role_id"):
        role_id = _uuid(filters["role_id"], "Choose a role")
        stmt = stmt.where(SalesContact.id.in_(select(SalesContactRoleLink.contact_id).where(SalesContactRoleLink.role_id == role_id)))
    if filters.get("influence") == "influencer":
        codes = db.scalars(select(SalesContactInfluence.id).where(SalesContactInfluence.code.in_(("influencer", "strong_influencer")))).all()
        stmt = stmt.where(SalesContact.influence_id.in_(codes))
    elif filters.get("influence"):
        stmt = stmt.where(SalesContact.influence_id == _lookup_id(db, SalesContactInfluence, filters["influence"], required=True))
    if filters.get("relationship"):
        stmt = stmt.where(SalesContact.relationship_status_id == _lookup_id(db, SalesContactRelationship, filters["relationship"], required=True))
    follow = filters.get("follow_up")
    if follow == "completed":
        stmt = stmt.where(SalesContact.id.in_(select(SalesAccountActivity.contact_id).where(SalesAccountActivity.contact_id.is_not(None), SalesAccountActivity.completed_at.is_not(None))))
    elif follow in {"overdue", "today", "upcoming"}:
        today = date.today()
        when = SalesAccountActivity.follow_up_on < today
        if follow == "today":
            when = SalesAccountActivity.follow_up_on == today
        elif follow == "upcoming":
            when = SalesAccountActivity.follow_up_on > today
        stmt = stmt.where(SalesContact.id.in_(select(SalesAccountActivity.contact_id).where(SalesAccountActivity.contact_id.is_not(None), SalesAccountActivity.completed_at.is_(None), when)))
    if search.strip():
        term = f"%{search.strip().lower()}%"
        stmt = stmt.join(Customer, Customer.id == SalesContact.customer_id).where(or_(
            func.lower(SalesContact.first_name).like(term),
            func.lower(SalesContact.last_name).like(term),
            func.lower(SalesContact.first_name + " " + SalesContact.last_name).like(term),
            func.lower(Customer.name).like(term),
            func.lower(Customer.code).like(term),
            func.lower(SalesContact.job_title).like(term),
            func.lower(SalesContact.work_email).like(term),
            func.lower(SalesContact.work_phone).like(term),
            func.lower(SalesContact.mobile_phone).like(term),
        ))
    return stmt


def _sort(stmt, sort):
    descending = str(sort or "").startswith("-")
    key = str(sort or "name").lstrip("-")
    column = SalesContact.first_name
    if key == "title":
        column = SalesContact.job_title
    elif key == "country":
        column = SalesContact.country
    elif key == "last_contact":
        column = SalesContact.last_contact_on
    ordered = column.desc() if descending else column.asc()
    return stmt.order_by(ordered, SalesContact.id.asc())


def _summary(db, row: SalesContact) -> dict:
    customer = row.customer or db.get(Customer, row.customer_id)
    roles = db.scalars(select(SalesContactRole).join(SalesContactRoleLink, SalesContactRoleLink.role_id == SalesContactRole.id).where(SalesContactRoleLink.contact_id == row.id)).all()
    follow = db.scalar(select(func.min(SalesAccountActivity.follow_up_on)).where(SalesAccountActivity.contact_id == row.id, SalesAccountActivity.completed_at.is_(None), SalesAccountActivity.follow_up_on.is_not(None)))
    last_activity = db.scalar(select(func.max(SalesAccountActivity.activity_on)).where(SalesAccountActivity.contact_id == row.id))
    last_contact = max(filter(None, [row.last_contact_on, last_activity]), default=None)
    owner = row.owner or (db.get(User, row.owner_user_id) if row.owner_user_id else None)
    return {
        "id": row.id,
        "customer_id": row.customer_id,
        "account_name": customer.name if customer else "",
        "account_code": customer.code if customer else "",
        "full_name": f"{row.first_name} {row.last_name}".strip(),
        "first_name": row.first_name,
        "last_name": row.last_name,
        "job_title": row.job_title,
        "department": row.department,
        "roles": [{"id": role.id, "code": role.code, "name": role.name} for role in roles],
        "influence_name": row.influence.name if row.influence else "Unknown",
        "relationship_name": row.relationship_status.name if row.relationship_status else "Not Contacted",
        "owner_user_id": row.owner_user_id,
        "owner_name": f"{owner.first_name} {owner.last_name}".strip() if owner else "Unassigned",
        "work_email": row.work_email,
        "work_phone": row.work_phone,
        "mobile_phone": row.mobile_phone,
        "country": row.country,
        "location": row.location,
        "last_contact_on": last_contact,
        "next_follow_up_on": follow,
        "verification_status": row.verification_status,
        "source_type": row.source_type,
    }


def _detail(db, row: SalesContact) -> dict:
    payload = _summary(db, row)
    profile = db.get(CustomerSalesProfile, row.customer_id)
    account_owner = db.get(User, profile.owner_user_id) if profile and profile.owner_user_id else None
    payload.update({
        "alternate_email": row.alternate_email,
        "linkedin_url": row.linkedin_url,
        "other_profile_url": row.other_profile_url,
        "preferred_method": row.preferred_method,
        "source_reference": row.source_reference,
        "recorded_on": row.recorded_on,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "influence_id": row.influence_id,
        "relationship_status_id": row.relationship_status_id,
        "account_owner_name": f"{account_owner.first_name} {account_owner.last_name}".strip() if account_owner else "Unassigned",
        "account_qualification": profile.qualification_status.name if profile and profile.qualification_status else "Not Reviewed",
        "account_potential": profile.priority.name if profile and profile.priority else "Not Assessed",
        "notes": list_notes(db, row.id),
        "activities": contact_activities(db, row.id),
    })
    return payload


def _duplicates(db, customer_id, data, exclude_id) -> list[dict]:
    warnings = []
    email = str(data.get("work_email") or "").strip().lower()
    phone = _digits(data.get("work_phone") or data.get("mobile_phone") or "")
    first = str(data.get("first_name") or "").strip().lower()
    last = str(data.get("last_name") or "").strip().lower()
    clauses = [SalesContact.customer_id == customer_id]
    if email:
        clauses.append(or_(func.lower(SalesContact.work_email) == email, func.lower(SalesContact.alternate_email) == email))
    if phone:
        clauses.append(or_(SalesContact.work_phone.is_not(None), SalesContact.mobile_phone.is_not(None)))
    rows = db.scalars(select(SalesContact).where(or_(*clauses))).all()
    for row in rows:
        if exclude_id and row.id == exclude_id:
            continue
        reasons = []
        if email and email in {str(row.work_email or "").lower(), str(row.alternate_email or "").lower()}:
            reasons.append("same email")
        if phone and phone in {_digits(row.work_phone or ""), _digits(row.mobile_phone or "")}:
            reasons.append("same phone")
        if first and last and row.customer_id == customer_id and row.first_name.lower() == first and row.last_name.lower() == last:
            reasons.append("same name on this account")
        if reasons:
            warnings.append({"contact_id": row.id, "id": row.id, "full_name": f"{row.first_name} {row.last_name}".strip(), "reasons": reasons})
    return warnings


def _bulk_change(db, action, value):
    if action == "owner":
        owner = _owner(db, value)
        if owner is None:
            raise ProTrackValidationError("Choose a contact owner")
        person = db.get(User, owner)
        label = f"{person.first_name} {person.last_name}".strip()

        def apply_change(row):
            previous = f"{row.owner.first_name} {row.owner.last_name}".strip() if row.owner else "Unassigned"
            if row.owner_user_id == owner:
                return previous, False
            row.owner_user_id = owner
            return previous, True
        return label, apply_change
    if action == "relationship":
        status_id = _lookup_id(db, SalesContactRelationship, value, required=True)
        status = db.get(SalesContactRelationship, status_id)

        def apply_change(row):
            previous = row.relationship_status.name if row.relationship_status else "Not Contacted"
            if row.relationship_status_id == status_id:
                return previous, False
            row.relationship_status_id = status_id
            return previous, True
        return status.name, apply_change
    status = str(value or "")
    if status not in VERIFICATION:
        raise ProTrackValidationError("Choose a verification status")

    def apply_change(row):
        previous = row.verification_status
        if previous == status:
            return previous, False
        row.verification_status = status
        return previous, True
    return status, apply_change


def _seed(db, model, rows) -> None:
    existing = {row.code for row in db.scalars(select(model)).all()}
    for index, (code, name) in enumerate(rows):
        if code not in existing:
            db.add(model(code=code, name=name, sort_order=index))


def _options(db, model):
    return [{"id": row.id, "code": row.code, "name": row.name} for row in db.scalars(select(model).where(model.is_active.is_(True)).order_by(model.sort_order)).all()]


def _as_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _lookup_id(db, model, value, required=False):
    if value in (None, ""):
        return None
    parsed = None
    try:
        parsed = uuid.UUID(str(value))
    except ValueError:
        parsed = None
    if db is None:
        raise ProTrackValidationError("Choose a valid option")
    row = db.get(model, parsed) if parsed else db.scalar(select(model).where(model.code == str(value)))
    if row is None or not row.is_active:
        if required or value not in (None, ""):
            raise ProTrackValidationError("Choose a valid option")
        return None
    return row.id


def _owner(db, value):
    if value in (None, ""):
        return None
    owner_id = _uuid(value, "Choose an active employee")
    owner = db.get(User, owner_id)
    if owner is None or not owner.is_active or owner.is_deleted or owner.is_archived or owner.user_type != UserType.employee:
        raise ProTrackValidationError("Contact owner must be an active employee")
    return owner.id


def _contact(db, contact_id):
    row = db.get(SalesContact, contact_id)
    if row is None:
        raise ProTrackValidationError("Contact not found", status_code=404)
    return row


def _customer(db, customer_id):
    row = db.get(Customer, customer_id)
    if row is None:
        raise ProTrackValidationError("Account not found", status_code=404)
    return row


def _uuid(value, message):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError) as exc:
        raise ProTrackValidationError(message) from exc


def _digits(value) -> str:
    return _PHONE_DIGITS.sub("", str(value or ""))


def _influence_count(db, lookup_id) -> int:
    if lookup_id is None:
        return 0
    return int(db.scalar(select(func.count()).select_from(SalesContact).where(SalesContact.influence_id == lookup_id)) or 0)


def _status_count(db, code) -> int:
    lookup_id = db.scalar(select(SalesContactRelationship.id).where(SalesContactRelationship.code == code))
    return int(db.scalar(select(func.count()).select_from(SalesContact).where(SalesContact.relationship_status_id == lookup_id)) or 0)


def _follow_count(db, kind) -> int:
    today = date.today()
    column = SalesAccountActivity.follow_up_on
    when = column < today if kind == "overdue" else column > today
    return int(db.scalar(select(func.count(func.distinct(SalesAccountActivity.contact_id))).where(SalesAccountActivity.contact_id.is_not(None), SalesAccountActivity.completed_at.is_(None), when)) or 0)
