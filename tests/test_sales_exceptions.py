"""Exception review does not import held accounts."""

from __future__ import annotations

import io

from openpyxl import Workbook
from sqlalchemy import func, select

from app.models.models import Customer, User
from app.models.sales import SalesAccountType, SalesRelationshipStatus
from tests.conftest import IDS, login

HEADERS = [
    "Account ID", "Company Name", "Website", "Country", "State / Province", "City",
    "Account Currency", "Relationship Status", "Account Type", "Account Owner",
    "Parent Account ID", "Parent Account Name", "Sales Team Account Notes / Restrictions",
]


def _workbook(rows: list[list[object]]) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Company Discovery"
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _line(account_id, name, website, status="", account_type="", owner="", parent=""):
    return [account_id, name, website, "Canada", "Ontario", "Windsor", "CAD", status, account_type, owner, parent, "", ""]


def test_exception_review_does_not_import_held_accounts(client, session):
    admin = login(client, "admin@prosohm.com")
    client.get("/api/v1/sales/lookups", headers=admin)
    content = _workbook([
        _line("ACC-000130", "Ready Co", "https://ready.example", "Active Relationship", "Existing Customer"),
        _line("ACC-000131", "Held Co", "https://held.example", "New Prospect", owner="Unassigned"),
        _line("ACC-000132", "Bad Parent Co", "https://bad-parent.example", parent="NONE"),
    ])
    prepared = client.post(
        "/api/v1/sales/import-prep/dry-run",
        headers=admin,
        files={"workbook": ("sales_v17.xlsx", content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert prepared.status_code == 200
    batch_id = prepared.json()["batch"]["id"]
    assert prepared.json()["report"]["gate"]["eligible_inserts"] == 1
    authorized = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/authorize",
        headers=admin,
        json={"scope": "new-records-only", "expected_inserts": 1, "statement": "Authorize new records only for this test."},
    )
    assert authorized.status_code == 200
    executed = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/execute",
        headers=admin,
        json={"confirm": True},
    )
    assert executed.status_code == 200
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    denied = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/exceptions",
        headers=login(client, "binil@prosohm.com"),
    )
    assert denied.status_code == 403
    opened = client.post(f"/api/v1/sales/import-prep/batches/{batch_id}/exceptions", headers=admin)
    assert opened.status_code == 200
    assert opened.json()["created"] == 2
    assert opened.json()["customer_count_unchanged"] is True
    session.expire_all()
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000131")) is None
    again = client.post(f"/api/v1/sales/import-prep/batches/{batch_id}/exceptions", headers=admin)
    assert again.json()["created"] == 0
    board = client.get("/api/v1/sales/import-prep/exceptions/summary", headers=admin, params={"batch_id": batch_id})
    assert board.status_code == 200
    assert board.json()["total"] == 2
    assert board.json()["import_executed_by_this_review"] is False
    rows = client.get("/api/v1/sales/import-prep/exceptions", headers=admin, params={"batch_id": batch_id, "account_id": "ACC-000131"})
    held = rows.json()["exceptions"][0]
    assert held["application_status"] == "NOT IN APPLICATION"
    assert any(item.startswith("UNMATCHED") for item in held["categories"])
    assigned = client.post(
        f"/api/v1/sales/import-prep/exceptions/{held['id']}/assign",
        headers=admin,
        json={"owner_user_id": str(IDS["user_admin"])},
    )
    assert assigned.status_code == 200
    assert assigned.json()["readiness_status"] == "REVIEW IN PROGRESS"
    classified = client.post(
        f"/api/v1/sales/import-prep/exceptions/{held['id']}/classify",
        headers=admin,
        json={"classification": "READY FOR FUTURE IMPORT", "notes": "The source row can wait for a later batch."},
    )
    assert classified.status_code == 200
    assert classified.json()["readiness_status"] == "READY FOR FUTURE IMPORT"
    approved = client.post(
        f"/api/v1/sales/import-prep/exceptions/{held['id']}/approve-future",
        headers=admin,
        json={"statement": "Approved for a future import only. Do not import it now."},
    )
    assert approved.status_code == 200
    assert approved.json()["readiness_status"] == "APPROVED FOR FUTURE IMPORT"
    assert approved.json()["customer_count_unchanged"] is True
    session.expire_all()
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000131")) is None
    correction = client.post(
        f"/api/v1/sales/import-prep/exceptions/{held['id']}/corrections",
        headers=admin,
        json={"field_name": "relationship_status", "proposed_value": "Active Relationship", "reason": "Proposal only. The source workbook stays unchanged."},
    )
    assert correction.status_code == 200
    assert correction.json()["applied_at"] is None
    mappings = client.get("/api/v1/sales/import-prep/mappings", headers=admin, params={"batch_id": batch_id}).json()["mappings"]
    owner = next(row for row in mappings if row["source_value"] == "Unassigned")
    assert owner["confidence"] == "none"
    assert owner["suggested_value"] is None
    fuzzy = client.post(
        f"/api/v1/sales/import-prep/mappings/{owner['id']}/decide",
        headers=admin,
        json={"decision": "MAP TO USER — REQUIRES VALIDATION", "target_label": "Admin", "notes": "A partial name is not a user match."},
    )
    assert fuzzy.status_code == 409
    exact = client.post(
        f"/api/v1/sales/import-prep/mappings/{owner['id']}/decide",
        headers=admin,
        json={"decision": "MAP TO USER — REQUIRES VALIDATION", "target_label": "System Admin", "notes": "Validated against the existing user name."},
    )
    assert exact.status_code == 200
    users_before = int(session.scalar(select(func.count()).select_from(User)) or 0)
    types_before = int(session.scalar(select(func.count()).select_from(SalesAccountType)) or 0)
    statuses_before = int(session.scalar(select(func.count()).select_from(SalesRelationshipStatus)) or 0)
    session.expire_all()
    assert int(session.scalar(select(func.count()).select_from(User)) or 0) == users_before
    assert int(session.scalar(select(func.count()).select_from(SalesAccountType)) or 0) == types_before
    assert int(session.scalar(select(func.count()).select_from(SalesRelationshipStatus)) or 0) == statuses_before
    found = client.get("/api/v1/customers", headers=admin, params={"search": "ready.example", "country": "Canada"})
    assert found.status_code == 200
    assert any(item["code"] == "ACC-000130" for item in found.json()["items"])
    child = session.scalar(select(Customer).where(Customer.code == "ACC-000130"))
    parent = Customer(name="Parent Co", code="ACC-000140", country="Canada")
    other = Customer(name="Other Co", code="ACC-000141", country="Canada")
    session.add_all([parent, other])
    session.commit()
    linked = client.post(
        f"/api/v1/sales/import-prep/accounts/{child.id}/parent",
        headers=admin,
        json={"parent_customer_id": str(parent.id)},
    )
    assert linked.status_code == 200
    assert linked.json()["parent"]["account_id"] == "ACC-000140"
    assert linked.json()["import_batch"]["outcome"] == "INSERTED"
    self_parent = client.post(
        f"/api/v1/sales/import-prep/accounts/{child.id}/parent",
        headers=admin,
        json={"parent_customer_id": str(child.id)},
    )
    assert self_parent.status_code == 409
    client.post(
        f"/api/v1/sales/import-prep/accounts/{parent.id}/parent",
        headers=admin,
        json={"parent_customer_id": str(other.id)},
    )
    cycle = client.post(
        f"/api/v1/sales/import-prep/accounts/{other.id}/parent",
        headers=admin,
        json={"parent_customer_id": str(child.id)},
    )
    assert cycle.status_code == 409
