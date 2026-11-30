"""Follow-up queue actions stay on the activity and do not change the account or contact."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import func, select

from app.models.models import Customer
from app.models.sales import CustomerSalesProfile, SalesContact
from app.models.sales_import import SalesAccountSource
from tests.conftest import IDS, login


def test_work_queue_keeps_account_and_contact_ownership(client, session):
    admin = client.auth_headers
    designer = login(client, "binil@prosohm.com")
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    sources = int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0)
    session.close()

    assert client.get("/api/v1/sales/work-queue", headers=designer).status_code == 403
    account = client.post("/api/v1/customers", headers=admin, json={"name": "Queue Account", "code": "QUEUE-1"}).json()
    lookups = client.get("/api/v1/sales/contacts/lookups", headers=admin).json()
    influence = next(row["id"] for row in lookups["influences"] if row["code"] == "decision_maker")
    strong = next(row["id"] for row in lookups["influences"] if row["code"] == "strong_influencer")
    identified = next(row["id"] for row in lookups["relationships"] if row["code"] == "identified")
    sales_lookups = client.get("/api/v1/sales/lookups", headers=admin).json()
    qualified = next(row["id"] for row in sales_lookups["qualification_statuses"] if row["code"] == "qualified")
    high = next(row["id"] for row in sales_lookups["priorities"] if row["code"] == "high")
    created_profile = client.post(f"/api/v1/sales/profiles/{account['id']}", headers=admin, json={"qualification_status_id": qualified, "priority_id": high})
    assert created_profile.status_code == 201, created_profile.text
    contact = client.post(
        "/api/v1/sales/contacts",
        headers=admin,
        json={"customer_id": account["id"], "first_name": "Nora", "last_name": "Blake", "job_title": "Buyer", "influence_id": influence, "relationship_status_id": identified, "owner_user_id": str(IDS["user_pm"])},
    )
    assert contact.status_code == 201, contact.text
    contact_id = contact.json()["id"]
    influencer = client.post(
        "/api/v1/sales/contacts",
        headers=admin,
        json={"customer_id": account["id"], "first_name": "Owen", "last_name": "Pike", "influence_id": strong},
    )
    assert influencer.status_code == 201, influencer.text
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    account_only = client.post(
        f"/api/v1/sales/profiles/{account['id']}/activities",
        headers=admin,
        json={"activity_type": "research", "activity_on": yesterday, "summary": "Review the plant", "follow_up_on": yesterday, "priority": "high"},
    )
    assert account_only.status_code == 201, account_only.text
    linked = client.post(
        f"/api/v1/sales/profiles/{account['id']}/activities",
        headers=admin,
        json={"activity_type": "phone_call", "activity_on": today, "summary": "Call Nora", "follow_up_on": today, "contact_id": contact_id, "owner_user_id": str(IDS["user_pm"])},
    )
    assert linked.status_code == 201, linked.text
    assert linked.json()["contact_id"] == contact_id
    assert linked.json()["priority"] == "normal"
    upcoming = client.post(
        f"/api/v1/sales/profiles/{account['id']}/activities",
        headers=admin,
        json={"activity_type": "email", "activity_on": today, "summary": "Send the note", "follow_up_on": tomorrow},
    )
    assert upcoming.status_code == 201, upcoming.text
    loose = client.post(
        f"/api/v1/sales/profiles/{account['id']}/activities",
        headers=admin,
        json={"activity_type": "other", "activity_on": today, "summary": "Unassigned follow-up", "follow_up_on": tomorrow, "owner_user_id": str(IDS["user_admin"])},
    )
    assert loose.status_code == 201, loose.text
    cleared = client.patch(f"/api/v1/sales/activities/{loose.json()['id']}", headers=admin, json={"owner_user_id": None})
    assert cleared.status_code == 200, cleared.text

    overdue = client.get("/api/v1/sales/work-queue?queue=overdue", headers=admin)
    assert overdue.status_code == 200, overdue.text
    assert any(row["id"] == account_only.json()["id"] and row["contact_name"] is None for row in overdue.json()["items"])
    due = client.get("/api/v1/sales/work-queue?queue=due_today&sort=contact", headers=admin)
    assert any(row["id"] == linked.json()["id"] and row["contact_name"] == "Nora Blake" for row in due.json()["items"])
    later = client.get(f"/api/v1/sales/work-queue?queue=upcoming&page_size=1&sort=-follow_up", headers=admin)
    assert later.json()["total"] >= 1 and later.json()["page_size"] == 1
    mine = client.get(f"/api/v1/sales/work-queue?queue=my_work&owner_user_id={IDS['user_pm']}", headers=admin)
    assert all(row["owner_user_id"] == str(IDS["user_admin"]) for row in mine.json()["items"])
    assert any(row["id"] == account_only.json()["id"] for row in mine.json()["items"])
    owned = client.get(f"/api/v1/sales/work-queue?queue=open&owner_user_id={IDS['user_pm']}", headers=admin)
    assert any(row["id"] == linked.json()["id"] for row in owned.json()["items"])
    unassigned = client.get("/api/v1/sales/work-queue?queue=unassigned", headers=admin)
    assert any(row["id"] == loose.json()["id"] for row in unassigned.json()["items"])

    changed = client.patch(f"/api/v1/sales/activities/{account_only.json()['id']}", headers=admin, json={"priority": "urgent", "follow_up_on": tomorrow})
    assert changed.status_code == 200, changed.text
    assert changed.json()["priority"] == "urgent"
    done = client.patch(
        f"/api/v1/sales/activities/{linked.json()['id']}",
        headers=admin,
        json={"completed": True, "outcome": "Spoke with Nora"},
    )
    assert done.status_code == 200, done.text
    completed = client.get("/api/v1/sales/work-queue?queue=completed", headers=admin)
    assert any(row["id"] == linked.json()["id"] and row["outcome"] == "Spoke with Nora" for row in completed.json()["items"])
    still_open = client.get("/api/v1/sales/work-queue?queue=open", headers=admin)
    assert all(row["id"] != linked.json()["id"] for row in still_open.json()["items"])
    summary = client.get("/api/v1/sales/work-queue/summary", headers=admin)
    assert summary.status_code == 200
    assert summary.json()["open"] >= 1
    assert "completion_rate_basis" in summary.json()
    gap = client.get("/api/v1/sales/work-queue/gaps", headers=admin)
    assert gap.status_code == 200, gap.text
    assert any(row["id"] == influencer.json()["id"] for row in gap.json()["strong_influencers"]["items"])
    assert any(row["id"] == contact_id for row in gap.json()["decision_makers"]["items"])

    saved = client.post(
        "/api/v1/sales/views",
        headers=admin,
        json={"name": "Queue overdue", "surface": "work_queue", "filters": {"queue": "overdue"}},
    )
    assert saved.status_code == 201, saved.text
    account_views = client.get("/api/v1/sales/views", headers=admin).json()["views"]
    assert all(row["name"] != "Queue overdue" for row in account_views)
    queue_views = client.get("/api/v1/sales/views?surface=work_queue", headers=admin).json()["views"]
    assert any(row["name"] == "Queue overdue" for row in queue_views)

    session.expire_all()
    profile = session.get(CustomerSalesProfile, UUID(account["id"]))
    person = session.get(SalesContact, UUID(contact_id))
    assert profile.qualification_status_id == UUID(qualified)
    assert profile.priority_id == UUID(high)
    assert profile.owner_user_id is None
    assert person.relationship_status_id == UUID(identified)
    assert person.owner_user_id == IDS["user_pm"]
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before + 1
    assert int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0) == sources
