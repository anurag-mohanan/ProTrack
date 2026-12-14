"""Customer directory for Sales. Every row is a canonical Prosohm customer."""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from urllib.parse import urlparse

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.models.models import Contact, Customer, Project, User
from app.models.sales import CustomerSalesProfile, SalesAccountActivity, SalesAccountNote

CLASSIFICATION = "existing"


def normalize_external_url(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if "://" not in text:
        if ":" in text.split("/")[0]:
            raise ProTrackValidationError("Enter a valid http or https link")
        text = f"https://{text}"
    parsed = urlparse(text)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or " " in parsed.netloc:
        raise ProTrackValidationError("Enter a valid http or https link")
    return text


def _eligible_owner(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if user is None or not user.is_active or user.is_deleted:
        raise ProTrackValidationError("Choose an active user as the customer owner")
    return user


def search_owners(db: Session, *, search: str | None) -> dict:
    stmt = select(User).where(User.is_active.is_(True), User.is_deleted.is_(False))
    if search and search.strip():
        term = f"%{search.strip()}%"
        full_name = User.first_name + " " + User.last_name
        stmt = stmt.where(or_(User.first_name.ilike(term), User.last_name.ilike(term), full_name.ilike(term), User.email.ilike(term)))
    rows = list(db.scalars(stmt.order_by(User.last_name.asc(), User.first_name.asc()).limit(20)).all())
    return {"items": [{"id": row.id, "label": _person(row) or row.email, "email": row.email} for row in rows]}


def _person(user: User | None) -> str | None:
    if user is None:
        return None
    name = f"{user.first_name} {user.last_name}".strip()
    return name or None


def _contact_name(contact: Contact | None) -> str | None:
    if contact is None:
        return None
    return f"{contact.first_name} {contact.last_name}".strip()


def _primary(db: Session, customer_id: uuid.UUID) -> Contact | None:
    return db.scalar(
        select(Contact)
        .where(Contact.customer_id == customer_id, Contact.is_active.is_(True), Contact.is_primary.is_(True))
        .order_by(Contact.created_at.asc())
    )


def _last_activity(db: Session, customer_id: uuid.UUID) -> date | None:
    return db.scalar(
        select(func.max(SalesAccountActivity.activity_on)).where(SalesAccountActivity.customer_id == customer_id)
    )


def _profile(db: Session, customer: Customer) -> CustomerSalesProfile:
    profile = db.get(CustomerSalesProfile, customer.id)
    if profile is None:
        profile = CustomerSalesProfile(customer_id=customer.id)
        db.add(profile)
        db.flush()
    return profile


def _row(db: Session, customer: Customer) -> dict:
    contact = _primary(db, customer.id)
    profile = db.get(CustomerSalesProfile, customer.id)
    owner = db.get(User, profile.owner_user_id) if profile and profile.owner_user_id else None
    return {
        "id": customer.id,
        "name": customer.name,
        "code": customer.code,
        "classification": CLASSIFICATION,
        "is_active": customer.is_active,
        "website": customer.website,
        "linkedin_url": customer.linkedin_url,
        "city": customer.city,
        "state": customer.state,
        "country": customer.country,
        "industry": customer.industry,
        "customer_since": customer.customer_since or (customer.created_at.date() if customer.created_at else None),
        "owner_user_id": profile.owner_user_id if profile else None,
        "owner_name": _person(owner),
        "primary_contact_id": contact.id if contact else None,
        "primary_contact_name": _contact_name(contact),
        "primary_contact_title": contact.job_title if contact else None,
        "primary_contact_email": contact.email if contact else None,
        "primary_contact_phone": contact.phone if contact else None,
        "primary_contact_linkedin": contact.linkedin_url if contact else None,
        "last_activity_on": _last_activity(db, customer.id),
        "missing_primary_contact": contact is None,
    }


def _filtered(db: Session, filters: dict):
    stmt = select(Customer)
    if filters.get("search"):
        term = f"%{str(filters['search']).strip()}%"
        full_name = Contact.first_name + " " + Contact.last_name
        contact_ids = select(Contact.customer_id).where(or_(
            Contact.first_name.ilike(term),
            Contact.last_name.ilike(term),
            full_name.ilike(term),
            Contact.email.ilike(term),
        ))
        clauses = [
            Customer.name.ilike(term),
            Customer.code.ilike(term),
            Customer.website.ilike(term),
            Customer.city.ilike(term),
            Customer.state.ilike(term),
            Customer.country.ilike(term),
            Customer.id.in_(contact_ids),
        ]
        try:
            clauses.append(Customer.id == uuid.UUID(str(filters["search"]).strip()))
        except ValueError:
            pass
        stmt = stmt.where(or_(*clauses))
    status = filters.get("status") or "active"
    if status == "active":
        stmt = stmt.where(Customer.is_active.is_(True))
    elif status == "inactive":
        stmt = stmt.where(Customer.is_active.is_(False))
    if filters.get("country"):
        stmt = stmt.where(Customer.country.ilike(str(filters["country"]).strip()))
    if filters.get("state"):
        stmt = stmt.where(Customer.state.ilike(str(filters["state"]).strip()))
    if filters.get("owner_user_id"):
        try:
            owner_id = uuid.UUID(str(filters["owner_user_id"]))
        except ValueError as exc:
            raise ProTrackValidationError("Owner is not a valid user id") from exc
        stmt = stmt.join(CustomerSalesProfile, CustomerSalesProfile.customer_id == Customer.id).where(
            CustomerSalesProfile.owner_user_id == owner_id
        )
    try:
        since_from = date.fromisoformat(str(filters["since_from"])) if filters.get("since_from") else None
        since_to = date.fromisoformat(str(filters["since_to"])) if filters.get("since_to") else None
    except ValueError as exc:
        raise ProTrackValidationError("Customer since dates must use YYYY-MM-DD") from exc
    if since_from:
        stmt = stmt.where(Customer.customer_since >= since_from)
    if since_to:
        stmt = stmt.where(Customer.customer_since <= since_to)
    if filters.get("missing_website"):
        stmt = stmt.where(or_(Customer.website.is_(None), Customer.website == ""))
    if filters.get("missing_linkedin"):
        stmt = stmt.where(or_(Customer.linkedin_url.is_(None), Customer.linkedin_url == ""))
    if filters.get("missing_primary_contact"):
        primary_ids = select(Contact.customer_id).where(Contact.is_primary.is_(True), Contact.is_active.is_(True))
        stmt = stmt.where(Customer.id.notin_(primary_ids))
    if filters.get("activity") == "none":
        active_ids = select(SalesAccountActivity.customer_id)
        stmt = stmt.where(Customer.id.notin_(active_ids))
    elif filters.get("activity") in {"30", "90"}:
        cutoff = date.today() - timedelta(days=int(filters["activity"]))
        recent = select(SalesAccountActivity.customer_id).where(SalesAccountActivity.activity_on >= cutoff)
        stmt = stmt.where(Customer.id.in_(recent))
    return stmt


def _ordered(stmt, sort: str):
    descending = str(sort).startswith("-")
    key = str(sort)[1:] if descending else str(sort)
    column = {
        "name": Customer.name,
        "customer_since": Customer.customer_since,
        "country": Customer.country,
    }.get(key, Customer.name)
    direction = column.desc() if descending else column.asc()
    return stmt.order_by(Customer.is_active.desc(), direction, Customer.name.asc(), Customer.id.asc())


def list_directory(db: Session, *, page: int, page_size: int, sort: str, filters: dict) -> dict:
    stmt = _filtered(db, filters)
    total = int(db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0)
    rows = list(db.scalars(_ordered(stmt, sort).offset((page - 1) * page_size).limit(page_size)).all())
    return {
        "items": [_row(db, row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "classification": CLASSIFICATION,
    }


def get_customer(db: Session, customer_id: uuid.UUID) -> dict:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found", status_code=404)
    contacts = list(db.scalars(select(Contact).where(Contact.customer_id == customer.id, Contact.is_active.is_(True)).order_by(Contact.is_primary.desc(), Contact.last_name.asc())).all())
    notes = list(db.scalars(select(SalesAccountNote).where(SalesAccountNote.customer_id == customer.id).order_by(SalesAccountNote.created_at.desc(), SalesAccountNote.id.desc()).limit(8)).all())
    activities = list(db.scalars(select(SalesAccountActivity).where(SalesAccountActivity.customer_id == customer.id).order_by(SalesAccountActivity.activity_on.desc()).limit(8)).all())
    projects = list(db.scalars(select(Project).where(Project.customer_id == customer.id).order_by(Project.tool_number.asc()).limit(8)).all())
    body = _row(db, customer)
    body.update({
        "address": customer.address,
        "notes": customer.notes,
        "contacts": [{
            "id": item.id,
            "name": _contact_name(item),
            "job_title": item.job_title,
            "email": item.email,
            "phone": item.phone,
            "linkedin_url": item.linkedin_url,
            "is_primary": item.is_primary,
        } for item in contacts],
        "account_notes": [{"id": item.id, "body": item.body, "at": item.created_at} for item in notes],
        "activities": [{"id": item.id, "summary": item.summary, "activity_on": item.activity_on} for item in activities],
        "projects": [{"id": item.id, "tool_number": item.tool_number, "part_description": item.part_description} for item in projects],
    })
    return body


def _duplicate(db: Session, name: str, ignore: uuid.UUID | None = None) -> None:
    stmt = select(Customer.id).where(func.lower(Customer.name) == name.strip().lower())
    if ignore is not None:
        stmt = stmt.where(Customer.id != ignore)
    if db.scalar(stmt):
        raise ProTrackValidationError("A customer with this name already exists")


def create_customer(db: Session, actor: User, payload: dict) -> dict:
    name = str(payload.get("name") or "").strip()
    if not name:
        raise ProTrackValidationError("Company name is required")
    _duplicate(db, name)
    customer = Customer(
        name=name,
        code=(str(payload["code"]).strip() or None) if payload.get("code") else None,
        website=normalize_external_url(payload.get("website")),
        linkedin_url=normalize_external_url(payload.get("linkedin_url")),
        address=payload.get("address") or None,
        country=payload.get("country") or None,
        state=payload.get("state") or None,
        city=payload.get("city") or None,
        industry=payload.get("industry") or None,
        notes=payload.get("notes") or None,
        customer_since=payload.get("customer_since") or date.today(),
        is_active=True,
    )
    db.add(customer)
    db.flush()
    if payload.get("contact_name"):
        _add_contact(db, customer, payload, primary=True)
    if payload.get("owner_user_id"):
        profile = _profile(db, customer)
        profile.owner_user_id = _eligible_owner(db, uuid.UUID(str(payload["owner_user_id"]))).id
    db.commit()
    return get_customer(db, customer.id)


def update_customer(db: Session, actor: User, customer_id: uuid.UUID, changes: dict) -> dict:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found", status_code=404)
    if "name" in changes:
        name = str(changes["name"] or "").strip()
        if not name:
            raise ProTrackValidationError("Company name is required")
        _duplicate(db, name, customer.id)
        customer.name = name
    for field in ("address", "country", "state", "city", "industry", "notes", "customer_since", "is_active"):
        if field in changes:
            setattr(customer, field, changes[field] if changes[field] != "" else None)
    if "website" in changes:
        customer.website = normalize_external_url(changes["website"])
    if "linkedin_url" in changes:
        customer.linkedin_url = normalize_external_url(changes["linkedin_url"])
    if "owner_user_id" in changes:
        profile = _profile(db, customer)
        previous = profile.owner_user_id
        if changes["owner_user_id"]:
            owner = _eligible_owner(db, uuid.UUID(str(changes["owner_user_id"])))
            profile.owner_user_id = owner.id
        else:
            profile.owner_user_id = None
        if previous != profile.owner_user_id:
            previous_name = _person(db.get(User, previous) if previous else None) or "unassigned"
            next_name = _person(db.get(User, profile.owner_user_id) if profile.owner_user_id else None) or "unassigned"
            db.add(SalesAccountNote(
                customer_id=customer.id,
                author_id=actor.id,
                body=f"Customer owner changed from {previous_name} to {next_name}.",
            ))
    db.commit()
    return get_customer(db, customer.id)


def _split_name(value: str) -> tuple[str, str]:
    parts = value.strip().split(None, 1)
    if not parts:
        raise ProTrackValidationError("Contact name is required")
    return parts[0], parts[1] if len(parts) > 1 else ""


def _add_contact(db: Session, customer: Customer, payload: dict, *, primary: bool) -> Contact:
    first, last = _split_name(str(payload.get("contact_name") or payload.get("name") or ""))
    email = (payload.get("email") or payload.get("contact_email") or None)
    if email:
        existing = db.scalar(select(Contact).where(Contact.customer_id == customer.id, func.lower(Contact.email) == str(email).strip().lower()))
        if existing is not None:
            raise ProTrackValidationError("This contact email is already on the customer")
    if primary:
        for row in db.scalars(select(Contact).where(Contact.customer_id == customer.id, Contact.is_primary.is_(True))).all():
            row.is_primary = False
    contact = Contact(
        customer_id=customer.id,
        first_name=first,
        last_name=last,
        email=email,
        phone=payload.get("phone") or payload.get("contact_phone") or None,
        job_title=payload.get("job_title") or payload.get("contact_title") or None,
        linkedin_url=normalize_external_url(payload.get("contact_linkedin") or payload.get("linkedin_url")),
        is_primary=primary,
        is_active=True,
    )
    db.add(contact)
    return contact


def add_contact(db: Session, customer_id: uuid.UUID, payload: dict) -> dict:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found", status_code=404)
    primary = bool(payload.get("is_primary")) or _primary(db, customer.id) is None
    _add_contact(db, customer, payload, primary=primary)
    db.commit()
    return get_customer(db, customer.id)


def update_contact(db: Session, customer_id: uuid.UUID, contact_id: uuid.UUID, changes: dict) -> dict:
    contact = db.get(Contact, contact_id)
    if contact is None or contact.customer_id != customer_id:
        raise ProTrackValidationError("Contact not found on this customer", status_code=404)
    if changes.get("name"):
        contact.first_name, contact.last_name = _split_name(str(changes["name"]))
    for source, target in (("job_title", "job_title"), ("email", "email"), ("phone", "phone")):
        if source in changes:
            setattr(contact, target, changes[source] or None)
    if changes.get("email"):
        duplicate = db.scalar(
            select(Contact).where(
                Contact.customer_id == customer_id,
                Contact.id != contact.id,
                func.lower(Contact.email) == str(changes["email"]).strip().lower(),
            )
        )
        if duplicate is not None:
            raise ProTrackValidationError("This contact email is already on the customer")
    if "linkedin_url" in changes:
        contact.linkedin_url = normalize_external_url(changes["linkedin_url"])
    if changes.get("is_primary"):
        for row in db.scalars(select(Contact).where(Contact.customer_id == customer_id, Contact.is_primary.is_(True))).all():
            row.is_primary = False
        contact.is_primary = True
    db.commit()
    return get_customer(db, customer_id)


def deactivate_contact(db: Session, customer_id: uuid.UUID, contact_id: uuid.UUID) -> dict:
    contact = db.get(Contact, contact_id)
    if contact is None or contact.customer_id != customer_id:
        raise ProTrackValidationError("Contact not found on this customer", status_code=404)
    contact.is_active = False
    contact.is_primary = False
    db.commit()
    return get_customer(db, customer_id)


def add_note(db: Session, actor: User, customer_id: uuid.UUID, body: str) -> dict:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found", status_code=404)
    text = body.strip()
    if not text:
        raise ProTrackValidationError("Note text is required")
    db.add(SalesAccountNote(customer_id=customer.id, author_id=actor.id, body=text))
    db.commit()
    return get_customer(db, customer.id)
