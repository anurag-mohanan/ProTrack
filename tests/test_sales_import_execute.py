"""Authorized sales import. Writes only new Account IDs in the test database."""

from __future__ import annotations

import io

from openpyxl import Workbook
from sqlalchemy import func, select

from app.models.enums import ActivityAction
from app.models.models import Activity, Customer
from app.models.sales import CustomerSalesProfile
from tests.conftest import login

HEADERS = [
    "Account ID",
    "Company Name",
    "Website",
    "Country",
    "State / Province",
    "City",
    "Account Currency",
    "Relationship Status",
    "Account Type",
    "Account Owner",
    "Parent Account ID",
    "Parent Account Name",
    "Sales Team Account Notes / Restrictions",
]
STATEMENT = "Authorize new records only. Existing customers stay unchanged."


def _workbook(rows: list[list[object]]) -> bytes:
    book = Workbook()
    worksheet = book.active
    worksheet.title = "Company Discovery"
    worksheet.append(HEADERS)
    for row in rows:
        worksheet.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _post_dry_run(client, headers, content: bytes):
    return client.post(
        "/api/v1/sales/import-prep/dry-run",
        headers=headers,
        files={"workbook": ("sales_v16.xlsx", content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )


def _row(account_id, name, website="https://clean.example", currency="CAD", status="", account_type="", owner="", parent="", parent_name="", notes=""):
    return [account_id, name, website, "Canada", "Ontario", "Windsor", currency, status, account_type, owner, parent, parent_name, notes]


def test_designer_cannot_authorize_an_import(client):
    response = client.post(
        "/api/v1/sales/import-prep/batches/00000000-0000-4000-8000-000000000099/authorize",
        headers=login(client, "binil@prosohm.com"),
        json={"scope": "new-records-only", "expected_inserts": 0, "statement": STATEMENT},
    )
    assert response.status_code == 403


def test_duplicate_account_ids_block_authorization(client):
    admin = login(client, "admin@prosohm.com")
    content = _workbook([
        _row("ACC-000001", "First Tool"),
        _row("ACC-000001", "First Tool Copy"),
    ])
    prepared = _post_dry_run(client, admin, content)
    assert prepared.status_code == 200
    assert prepared.json()["report"]["gate"]["decision"] == "BLOCKED"
    response = client.post(
        f"/api/v1/sales/import-prep/batches/{prepared.json()['batch']['id']}/authorize",
        headers=admin,
        json={"scope": "new-records-only", "expected_inserts": 0, "statement": STATEMENT},
    )
    assert response.status_code == 409


def test_authorized_import_inserts_only_new_records_and_is_idempotent(client, session):
    client.get("/api/v1/sales/lookups", headers=client.auth_headers)
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    existing = Customer(name="Existing Tool", code="ACC-000010", website="https://example.com", country="Canada")
    session.add(existing)
    session.commit()
    existing_id = existing.id
    admin = login(client, "admin@prosohm.com")
    content = _workbook([
        _row("ACC-000030", "Clean Tooling Co", website="https://clean.example", status="Active Relationship", account_type="Existing Customer", notes="Keep this sales note."),
        _row("ACC-000031", "Warning Co", website="https://warning.example", status="Not A Lookup"),
        _row("ACC-000032", "Bad Parent", website="https://parent.example", parent="NONE", parent_name="Nobody"),
        _row("ACC-000010", "Existing Tool", website="https://example.com"),
        _row("ACC-000033", "Domain Twin A", website="https://shared.example"),
        _row("ACC-000034", "Domain Twin B", website="https://shared.example"),
    ])
    prepared = _post_dry_run(client, admin, content)
    assert prepared.status_code == 200
    body = prepared.json()
    gate = body["report"]["gate"]
    assert gate["decision"] == "REQUIRES MANUAL REVIEW"
    assert gate["eligible_inserts"] == 1
    batch_id = body["batch"]["id"]
    wrong = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/authorize",
        headers=admin,
        json={"scope": "new-records-only", "expected_inserts": 99, "statement": STATEMENT},
    )
    assert wrong.status_code == 409
    unconfirmed = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/execute",
        headers=admin,
        json={"confirm": False},
    )
    assert unconfirmed.status_code == 409
    authorized = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/authorize",
        headers=admin,
        json={"scope": "new-records-only", "expected_inserts": 1, "statement": STATEMENT},
    )
    assert authorized.status_code == 200
    assert authorized.json()["status"] == "AUTHORIZED"
    executed = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/execute",
        headers=admin,
        json={"confirm": True},
    )
    assert executed.status_code == 200, executed.text
    result = executed.json()
    assert result["inserted"] == 1
    assert result["updated"] == 0
    assert result["rejected"] == 1
    assert result["review"] == 3
    assert result["skipped"] == 1
    assert result["failed"] == 0
    assert result["reconciliation_status"] == "RECONCILED WITH WARNINGS"
    assert result["status"] == "COMPLETED WITH WARNINGS"
    assert result["customer_count_after"] == before + 2
    session.expire_all()
    created = session.scalar(select(Customer).where(Customer.code == "ACC-000030"))
    assert created is not None
    assert created.name == "Clean Tooling Co"
    assert created.country == "Canada"
    assert created.default_currency_code == "CAD"
    assert created.code == "ACC-000030"
    profile = session.get(CustomerSalesProfile, created.id)
    assert profile is not None
    assert profile.notes == "Keep this sales note."
    assert profile.account_type_id is not None
    assert profile.relationship_status_id is not None
    kept = session.get(Customer, existing_id)
    assert kept.name == "Existing Tool"
    assert kept.website == "https://example.com"
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000031")) is None
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000032")) is None
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000033")) is None
    found = client.get("/api/v1/customers", headers=admin, params={"search": "ACC-000030"})
    assert found.status_code == 200
    assert found.json()["items"][0]["code"] == "ACC-000030"
    assert found.json()["items"][0]["country"] == "Canada"
    audited = session.scalar(
        select(func.count()).select_from(Activity).where(Activity.action == ActivityAction.import_completed)
    )
    assert audited >= 1
    again = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/execute",
        headers=admin,
        json={"confirm": True},
    )
    assert again.status_code == 409
    session.expire_all()
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before + 2


def test_failed_import_rolls_back_and_can_be_retried(client, session, monkeypatch):
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    admin = login(client, "admin@prosohm.com")
    content = _workbook([
        _row("ACC-000040", "Retry One", website="https://retry-one.example"),
        _row("ACC-000041", "Retry Two", website="https://retry-two.example"),
    ])
    prepared = _post_dry_run(client, admin, content)
    assert prepared.status_code == 200
    assert prepared.json()["report"]["gate"]["eligible_inserts"] == 2
    batch_id = prepared.json()["batch"]["id"]
    authorized = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/authorize",
        headers=admin,
        json={"scope": "new-records-only", "expected_inserts": 2, "statement": STATEMENT},
    )
    assert authorized.status_code == 200
    import app.services.sales_import_execute as execute_mod

    calls = {"n": 0}
    real = execute_mod._insert_new_account

    def fail_on_second(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("forced failure")
        return real(*args, **kwargs)

    monkeypatch.setattr(execute_mod, "_insert_new_account", fail_on_second)
    failed = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/execute",
        headers=admin,
        json={"confirm": True},
    )
    assert failed.status_code == 409
    monkeypatch.undo()
    session.expire_all()
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000040")) is None
    status = client.get(f"/api/v1/sales/import-prep/batches/{batch_id}/execution", headers=admin)
    assert status.status_code == 200
    assert status.json()["status"] == "ROLLED BACK"
    assert "unchanged" in status.json()["rollback_result"]
    retried = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/execute",
        headers=admin,
        json={"confirm": True},
    )
    assert retried.status_code == 200, retried.text
    assert retried.json()["inserted"] == 2
    assert retried.json()["reconciliation_status"] == "RECONCILED"
    session.expire_all()
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000040")).name == "Retry One"
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000041")).code == "ACC-000041"
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before + 2
