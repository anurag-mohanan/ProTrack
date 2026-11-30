"""Portfolio summaries and confirmed allocation. Test accounts are created here."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.models import Customer, User
from app.models.sales import CustomerSalesProfile
from app.models.sales_import import SalesAccountSource
from tests.conftest import IDS, login


def test_allocation_preview_and_execution_keep_other_fields(client, session):
    admin = client.auth_headers
    designer = login(client, "binil@prosohm.com")
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    sources = int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0)
    session.close()

    assert client.get("/api/v1/sales/portfolio", headers=designer).status_code == 403
    portfolio = client.get("/api/v1/sales/portfolio", headers=admin)
    assert portfolio.status_code == 200, portfolio.text
    assert portfolio.json()["unassigned"] >= portfolio.json()["total"] - portfolio.json()["assigned"]
    unset = next(row for row in portfolio.json()["owners"] if row["user_id"] == str(IDS["user_admin"]))
    assert unset["target_account_count"] is None

    target = client.put(
        f"/api/v1/sales/allocation-targets/{IDS['user_admin']}",
        headers=admin,
        json={"target_account_count": 1, "target_initial_review": None},
    )
    assert target.status_code == 200, target.text
    assert target.json()["target_account_count"] == 1

    created = [
        client.post("/api/v1/customers", headers=admin, json={"name": name, "code": code}).json()
        for name, code in (("Alloc Alpha", "ALLOC-A"), ("Alloc Beta", "ALLOC-B"), ("Alloc Gamma", "ALLOC-C"))
    ]
    session.expire_all()
    for code, country in (("ALLOC-A", "Canada"), ("ALLOC-B", "Canada"), ("ALLOC-C", "Germany")):
        row = session.scalar(select(Customer).where(Customer.code == code))
        row.country = country
    session.commit()
    session.close()
    ids = [row["id"] for row in created]
    owners = [str(IDS["user_admin"]), str(IDS["user_pm"])]

    balanced = client.post(
        "/api/v1/sales/allocations/preview",
        headers=admin,
        json={"method": "balanced", "customer_ids": ids, "owner_ids": owners},
    )
    assert balanced.status_code == 200, balanced.text
    counts = sorted(row["proposed"] for row in balanced.json()["owners"])
    assert counts == [1, 2]
    assert balanced.json()["unassigned"] == 3
    assert balanced.json()["reassigned"] == 0

    workload = client.post(
        "/api/v1/sales/allocations/preview",
        headers=admin,
        json={"method": "workload", "customer_ids": ids, "owner_ids": owners},
    )
    assert workload.status_code == 200, workload.text
    assert sum(row["proposed"] for row in workload.json()["owners"]) == 3
    assert any(row["target_account_count"] == 1 for row in workload.json()["owners"])

    grouped = client.post(
        "/api/v1/sales/allocations/preview",
        headers=admin,
        json={"method": "criteria", "criteria_field": "country", "customer_ids": ids, "owner_ids": owners},
    )
    assert grouped.status_code == 200, grouped.text
    canada = [row for row in grouped.json()["assignments"] if row["country"] == "Canada"]
    assert len({row["owner_id"] for row in canada}) == 1

    assert client.post(
        "/api/v1/sales/allocations/preview",
        headers=admin,
        json={"method": "balanced", "customer_ids": [ids[0], ids[0]], "owner_ids": owners},
    ).status_code == 422
    assert client.post(
        "/api/v1/sales/allocations/preview",
        headers=admin,
        json={"method": "balanced", "customer_ids": ids, "owner_ids": [str(uuid.uuid4())]},
    ).status_code == 422
    assert client.post(
        "/api/v1/sales/allocations",
        headers=admin,
        json={"method": "balanced", "confirm": False, "assignments": [{"customer_id": ids[0], "owner_id": owners[0]}]},
    ).status_code == 422

    plan = balanced.json()["assignments"]
    plan[0]["owner_id"] = owners[1]
    edited = client.post(
        "/api/v1/sales/allocations/preview",
        headers=admin,
        json={"method": "manual", "assignments": [{"customer_id": row["customer_id"], "owner_id": row["owner_id"]} for row in plan]},
    )
    assert edited.status_code == 200, edited.text
    applied = client.post(
        "/api/v1/sales/allocations",
        headers=admin,
        json={
            "method": "balanced",
            "confirm": True,
            "batch_name": "Initial review batch",
            "assignments": [{"customer_id": row["customer_id"], "owner_id": row["owner_id"]} for row in plan],
        },
    )
    assert applied.status_code == 200, applied.text
    assert applied.json()["allocation_method"] == "balanced"
    assert applied.json()["affected_count"] == 3

    session.expire_all()
    profiles = list(session.scalars(select(CustomerSalesProfile).where(CustomerSalesProfile.customer_id.in_([uuid.UUID(item) for item in ids]))).all())
    assert len(profiles) == 3
    assert all(row.qualification_status_id is None and row.priority_id is None and row.research_status_id is None for row in profiles)
    assert all(row.owner_user_id is not None for row in profiles)
    kept = session.get(Customer, IDS["customer"])
    assert kept.code
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before + 3
    assert int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0) == sources
    listed = client.get("/api/v1/customers?sales_owner_scope=assigned&search=ALLOC-&page_size=10", headers=admin)
    assert listed.status_code == 200
    assert listed.json()["total"] == 3
    history = client.get("/api/v1/sales/allocations/history", headers=admin)
    assert history.status_code == 200
    assert history.json()[0]["batch_name"] == "Initial review batch"
    assert "System Admin" in history.json()[0]["owners"] or "Project Manager" in history.json()[0]["owners"]
    person = session.get(User, IDS["user_binil"])
    person.is_active = False
    session.commit()
    session.close()
    rejected = client.post(
        "/api/v1/sales/allocations/preview",
        headers=admin,
        json={"method": "balanced", "customer_ids": ids, "owner_ids": [str(IDS["user_binil"]), owners[0]]},
    )
    assert rejected.status_code == 422, rejected.text
