"""Saved views, bulk field updates, and full-result sorting."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.models import Customer
from app.models.sales import CustomerSalesProfile
from app.models.sales_import import SalesAccountSource
from tests.conftest import IDS, login


def test_saved_views_and_bulk_updates_keep_other_fields(client, session):
    admin = client.auth_headers
    designer = login(client, "binil@prosohm.com")
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    sources = int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0)
    original = session.get(Customer, IDS["customer"])
    identity = (original.code, original.name)
    session.close()

    assert client.get("/api/v1/sales/views", headers=designer).status_code == 403
    presets = client.get("/api/v1/sales/views", headers=admin)
    assert presets.status_code == 200
    assert any(row["key"] == "not_reviewed" for row in presets.json()["presets"])
    assert client.post("/api/v1/sales/views", headers=designer, json={"name": "Mine", "filters": {}}).status_code == 403

    created = client.post(
        "/api/v1/sales/views",
        headers=admin,
        json={"name": "Canada queue", "description": "Open Canadian accounts", "filters": {"country": "Canada"}, "sort": "name"},
    )
    assert created.status_code == 201, created.text
    view_id = created.json()["id"]
    assert created.json()["visibility"] == "personal"
    renamed = client.patch(f"/api/v1/sales/views/{view_id}", headers=admin, json={"name": "Canada working queue"})
    assert renamed.status_code == 200
    copied = client.post(f"/api/v1/sales/views/{view_id}/duplicate", headers=admin)
    assert copied.status_code == 201
    shared_denied = client.patch(f"/api/v1/sales/views/{view_id}", headers=admin, json={"shared": True})
    assert shared_denied.status_code == 200
    assert shared_denied.json()["visibility"] == "shared"

    first = client.post("/api/v1/customers", headers=admin, json={"name": "Queue Alpha", "code": "QALPHA"}).json()
    second = client.post("/api/v1/customers", headers=admin, json={"name": "Queue Beta", "code": "QBETA"}).json()
    duplicate = client.post(
        "/api/v1/sales/bulk",
        headers=admin,
        json={"action": "qualification", "value": "researching", "customer_ids": [first["id"], first["id"]]},
    )
    assert duplicate.status_code == 422
    missing = client.post(
        "/api/v1/sales/bulk",
        headers=admin,
        json={"action": "qualification", "value": "researching", "customer_ids": [str(uuid.uuid4())]},
    )
    assert missing.status_code == 404
    assert client.post(
        "/api/v1/sales/bulk",
        headers=designer,
        json={"action": "qualification", "value": "researching", "customer_ids": [first["id"]]},
    ).status_code == 403

    preview = client.post(
        "/api/v1/sales/bulk/preview",
        headers=admin,
        json={"action": "qualification", "value": "researching", "customer_ids": [first["id"], second["id"]]},
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["count"] == 2
    applied = client.post(
        "/api/v1/sales/bulk",
        headers=admin,
        json={"action": "qualification", "value": "researching", "customer_ids": [first["id"], second["id"]]},
    )
    assert applied.status_code == 200, applied.text
    assert applied.json()["affected_count"] == 2
    filtered = client.post(
        "/api/v1/sales/bulk",
        headers=admin,
        json={"action": "research", "value": "in_progress", "filters": {"search": "QALPHA"}},
    )
    assert filtered.status_code == 200, filtered.text
    assert filtered.json()["affected_count"] == 1
    assigned = client.post(
        "/api/v1/sales/bulk",
        headers=admin,
        json={"action": "assign_owner", "value": str(IDS["user_admin"]), "customer_ids": [first["id"]]},
    )
    assert assigned.status_code == 200, assigned.text
    potential = client.post(
        "/api/v1/sales/bulk",
        headers=admin,
        json={"action": "potential", "value": "high", "customer_ids": [second["id"]]},
    )
    assert potential.status_code == 200, potential.text

    session.expire_all()
    alpha = session.get(CustomerSalesProfile, uuid.UUID(first["id"]))
    beta = session.get(CustomerSalesProfile, uuid.UUID(second["id"]))
    assert alpha.research_status_id is not None
    assert alpha.priority_id is None
    assert beta.research_status_id is None
    assert beta.owner_user_id is None
    assert beta.priority_id is not None
    kept = session.get(Customer, IDS["customer"])
    assert (kept.code, kept.name) == identity
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before + 2
    assert int(session.scalar(select(func.count()).select_from(SalesAccountSource)) or 0) == sources

    history = client.get("/api/v1/sales/bulk/history", headers=admin)
    assert history.status_code == 200
    assert any(row["operation"] == "potential" and row["affected_count"] == 1 for row in history.json())
    removed = client.delete(f"/api/v1/sales/views/{view_id}", headers=admin)
    assert removed.status_code == 204

    ordered = client.get("/api/v1/customers?search=Queue&sort=-name&page_size=1&page=1", headers=admin)
    assert ordered.status_code == 200
    assert ordered.json()["items"][0]["code"] == "QBETA"
    second_page = client.get("/api/v1/customers?search=Queue&sort=-name&page_size=1&page=2", headers=admin)
    assert second_page.json()["items"][0]["code"] == "QALPHA"
    assert ordered.json()["total"] == 2
