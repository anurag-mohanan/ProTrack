"""Sales contacts stay separate from account qualification and Account IDs."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import func, select

from app.models.models import Customer
from app.models.sales import CustomerSalesProfile
from app.models.sales_import import SalesAccountSource
from tests.conftest import IDS, login


def test_contact_records_do_not_change_the_account(client, session):
    admin = client.auth_headers
    designer = login(client, "binil@prosohm.com")
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    sources = int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0)
    kept = session.get(Customer, IDS["customer"])
    identity = (kept.code, kept.name)
    session.close()

    assert client.get("/api/v1/sales/contacts", headers=designer).status_code == 403
    account = client.post("/api/v1/customers", headers=admin, json={"name": "Contact Account", "code": "CONTACT-1"}).json()
    lookups = client.get("/api/v1/sales/contacts/lookups", headers=admin)
    assert lookups.status_code == 200, lookups.text
    tooling = next(row["id"] for row in lookups.json()["roles"] if row["code"] == "tooling_contact")
    buyer = next(row["id"] for row in lookups.json()["roles"] if row["code"] == "buyer")
    influence = next(row["id"] for row in lookups.json()["influences"] if row["code"] == "strong_influencer")
    identified = next(row["id"] for row in lookups.json()["relationships"] if row["code"] == "identified")

    duplicate = client.post(
        "/api/v1/sales/contacts/check-duplicates",
        headers=admin,
        json={"customer_id": account["id"], "first_name": "Ava", "last_name": "Stone", "work_email": "Ava@Example.com", "work_phone": "+1 (555) 0100"},
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["matches"] == []
    created = client.post(
        "/api/v1/sales/contacts",
        headers=admin,
        json={
            "customer_id": account["id"],
            "first_name": "Ava",
            "last_name": "Stone",
            "job_title": "Tooling Manager",
            "work_email": "Ava@Example.com",
            "work_phone": "+1 (555) 0100",
            "role_ids": [tooling, buyer],
            "influence_id": influence,
            "relationship_status_id": identified,
            "source_type": "linkedin",
            "verification_status": "not_verified",
            "owner_user_id": str(IDS["user_admin"]),
            "country": "Canada",
        },
    )
    assert created.status_code == 201, created.text
    contact_id = created.json()["id"]
    assert created.json()["work_email"] == "ava@example.com"
    assert len(created.json()["roles"]) == 2
    assert created.json()["influence_name"] == "Strong Influencer"
    assert created.json()["relationship_name"] == "Identified"
    assert created.json()["duplicate_warnings"] == []

    warned = client.post(
        "/api/v1/sales/contacts",
        headers=admin,
        json={"customer_id": account["id"], "first_name": "Ava", "last_name": "Stone", "work_email": "ava@example.com", "work_phone": "15550100"},
    )
    assert warned.status_code == 201, warned.text
    assert any("same email" in " ".join(row["reasons"]) for row in warned.json()["duplicate_warnings"])
    assert client.delete(f"/api/v1/sales/contacts/{contact_id}", headers=admin).status_code == 405

    note = client.post(f"/api/v1/sales/contacts/{contact_id}/notes", headers=admin, json={"body": "Met at the plant review."})
    assert note.status_code == 201, note.text
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    activity = client.post(
        f"/api/v1/sales/contacts/{contact_id}/activities",
        headers=admin,
        json={"activity_type": "visit", "activity_on": yesterday, "summary": "Plant visit", "follow_up_on": yesterday},
    )
    assert activity.status_code == 201, activity.text
    assert activity.json()["contact_id"] == contact_id
    account_activities = client.get(f"/api/v1/sales/profiles/{account['id']}/activities", headers=admin)
    assert account_activities.status_code == 200
    assert any(row["id"] == activity.json()["id"] for row in account_activities.json())

    listed = client.get(f"/api/v1/sales/contacts?search=Ava&follow_up=overdue&sort=name&page_size=1", headers=admin)
    assert listed.status_code == 200, listed.text
    assert listed.json()["total"] >= 1
    reassigned = client.post(
        "/api/v1/sales/contacts/bulk",
        headers=admin,
        json={"action": "owner", "value": str(IDS["user_pm"]), "contact_ids": [contact_id]},
    )
    assert reassigned.status_code == 200, reassigned.text
    assert reassigned.json()["affected_count"] == 1
    assert client.post(
        "/api/v1/sales/contacts/bulk",
        headers=admin,
        json={"action": "owner", "value": str(IDS["user_admin"]), "contact_ids": [contact_id, contact_id]},
    ).status_code == 422

    session.expire_all()
    profile = session.get(CustomerSalesProfile, UUID(account["id"]))
    assert profile is None or profile.qualification_status_id is None
    original = session.get(Customer, IDS["customer"])
    assert (original.code, original.name) == identity
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before + 1
    assert int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0) == sources
    summary = client.get("/api/v1/sales/contacts/summary", headers=admin)
    assert summary.status_code == 200
    assert summary.json()["total"] >= 2
