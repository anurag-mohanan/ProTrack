"""Phase 19 qualification, research, notes, and follow-ups stay on the existing customer."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import func, select

from app.models.models import Customer
from app.models.sales_import import SalesAccountSource
from tests.conftest import IDS, login


def _lookups(client, headers):
    response = client.get("/api/v1/sales/lookups", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_qualification_research_notes_and_follow_ups(client, session):
    admin = client.auth_headers
    designer = login(client, "binil@prosohm.com")
    lookups = _lookups(client, admin)
    qualified = next(row for row in lookups["qualification_statuses"] if row["code"] == "qualified")
    potential = next(row for row in lookups["priorities"] if row["code"] == "high")
    research = next(row for row in lookups["research_statuses"] if row["code"] == "in_progress")
    customer = session.get(Customer, IDS["customer"])
    original = (customer.code, customer.name, customer.notes)
    before_customers = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    before_sources = int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0)
    session.close()

    assert client.get("/api/v1/sales/work-summary", headers=designer).status_code == 403
    denied = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=designer,
        json={"qualification_status_id": qualified["id"]},
    )
    assert denied.status_code == 403

    created = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=admin,
        json={
            "qualification_status_id": qualified["id"],
            "priority_id": potential["id"],
            "research_status_id": research["id"],
            "owner_user_id": str(IDS["user_admin"]),
            "target_market": "Automotive tooling",
            "capabilities": "Mold design",
            "areas_of_interest": "Hot runners",
            "competitor_notes": "Two regional tool shops",
            "last_researched_on": "2026-11-01",
            "next_review_on": "2026-12-15",
        },
    )
    assert created.status_code == 201, created.text
    profile = created.json()["profile"]
    assert profile["qualification_name"] == "Qualified"
    assert profile["potential_name"] == "High"
    assert profile["research_name"] == "In Progress"
    assert profile["owner_name"] == "System Admin"
    assert profile["target_market"] == "Automotive tooling"
    assert created.json()["customer_code"] == original[0]

    changed = client.patch(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=admin,
        json={"qualification_status_id": next(row["id"] for row in lookups["qualification_statuses"] if row["code"] == "not_relevant")},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["profile"]["qualification_name"] == "Not Relevant"

    note_denied = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}/notes",
        headers=designer,
        json={"body": "Should not save"},
    )
    assert note_denied.status_code == 403
    first = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}/notes",
        headers=admin,
        json={"body": "Spoke with the engineering manager."},
    )
    second = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}/notes",
        headers=admin,
        json={"body": "They asked for a capability summary."},
    )
    assert first.status_code == 201 and second.status_code == 201
    notes = client.get(f"/api/v1/sales/profiles/{IDS['customer']}/notes", headers=admin)
    assert notes.status_code == 200
    bodies = [row["body"] for row in notes.json()]
    assert "Spoke with the engineering manager." in bodies
    assert "They asked for a capability summary." in bodies
    assert notes.json()[0]["author_name"] == "System Admin"

    today = date.today()
    activity = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}/activities",
        headers=admin,
        json={
            "activity_type": "phone_call",
            "activity_on": today.isoformat(),
            "summary": "Introduced the tooling offer.",
            "follow_up_on": (today - timedelta(days=1)).isoformat(),
            "owner_user_id": str(IDS["user_admin"]),
        },
    )
    assert activity.status_code == 201, activity.text
    activity_id = activity.json()["id"]
    bad_type = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}/activities",
        headers=admin,
        json={"activity_type": "sms", "activity_on": today.isoformat(), "summary": "No"},
    )
    assert bad_type.status_code == 422
    overdue = client.get("/api/v1/customers?follow_up=overdue&page_size=100", headers=admin)
    assert overdue.status_code == 200
    assert IDS["customer"] in {row["id"] for row in overdue.json()["items"]} or str(IDS["customer"]) in {row["id"] for row in overdue.json()["items"]}
    completed = client.patch(
        f"/api/v1/sales/activities/{activity_id}",
        headers=admin,
        json={"completed": True, "outcome": "Follow-up sent"},
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["completed_at"] is not None
    cleared = client.get("/api/v1/customers?follow_up=overdue&page_size=100", headers=admin)
    assert str(IDS["customer"]) not in {row["id"] for row in cleared.json()["items"]}

    qualified_list = client.get(
        f"/api/v1/customers?sales_qualification={qualified['id']}&page_size=100",
        headers=admin,
    )
    assert qualified_list.status_code == 200
    assert qualified_list.json()["items"] == []
    relevant = client.get("/api/v1/customers?sales_qualification=unreviewed&page_size=100", headers=admin)
    assert str(IDS["customer"]) not in {row["id"] for row in relevant.json()["items"]}
    held = client.get(
        f"/api/v1/customers?sales_qualification={next(row['id'] for row in lookups['qualification_statuses'] if row['code'] == 'not_relevant')}&page_size=100",
        headers=admin,
    )
    assert {row["id"] for row in held.json()["items"]} == {str(IDS["customer"])}
    by_owner = client.get(f"/api/v1/customers?sales_owner_user_id={IDS['user_admin']}&page_size=100", headers=admin)
    assert str(IDS["customer"]) in {row["id"] for row in by_owner.json()["items"]}
    by_research = client.get(f"/api/v1/customers?sales_research={research['id']}&page_size=100", headers=admin)
    assert {row["id"] for row in by_research.json()["items"]} == {str(IDS["customer"])}
    by_potential = client.get(f"/api/v1/customers?sales_potential={potential['id']}&page_size=100", headers=admin)
    assert {row["id"] for row in by_potential.json()["items"]} == {str(IDS["customer"])}
    other = client.post("/api/v1/customers", headers=admin, json={"name": "Still Unreviewed", "code": "UNREV", "city": "Windsor"})
    assert other.status_code == 201, other.text
    unreviewed = client.get("/api/v1/customers?sales_qualification=unreviewed&search=Windsor&page_size=100", headers=admin)
    assert {row["code"] for row in unreviewed.json()["items"]} == {"UNREV"}
    unassigned = client.get("/api/v1/customers?sales_owner_scope=unassigned&search=UNREV", headers=admin)
    assert {row["code"] for row in unassigned.json()["items"]} == {"UNREV"}

    summary = client.get("/api/v1/sales/work-summary", headers=admin)
    assert summary.status_code == 200, summary.text
    counts = {row["key"]: row["count"] for row in summary.json()["cards"]}
    assert counts["total"] == before_customers + 1
    assert counts["not_reviewed"] >= 1
    assert counts["qualified"] == 0
    assert counts["high_potential"] == 1
    assert counts["unassigned"] >= 1

    session.expire_all()
    kept = session.get(Customer, IDS["customer"])
    assert (kept.code, kept.name, kept.notes) == original
    assert int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0) == before_sources
    assert session.scalar(select(func.count()).select_from(Customer).where(Customer.code == "UNREV")) == 1
