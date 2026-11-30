"""Supplemental preparation uses approvals and does not insert customers."""

from __future__ import annotations

import io

from openpyxl import Workbook
from sqlalchemy import func, select

from app.models.models import Customer
from app.models.sales_import import SalesImportBatch
from tests.conftest import login

HEADERS = [
    "Account ID", "Company Name", "Website", "Country", "State / Province", "City",
    "Account Currency", "Relationship Status", "Account Type", "Account Owner",
    "Parent Account ID", "Parent Account Name", "Sales Team Account Notes / Restrictions",
]


def _workbook() -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Company Discovery"
    sheet.append(HEADERS)
    sheet.append(["ACC-000230", "Clean Supplemental", "https://clean-supp.example", "Canada", "", "", "CAD", "", "", "", "", "", ""])
    sheet.append(["ACC-000231", "Held Supplemental", "https://held-supp.example", "Canada", "", "", "CAD", "New Prospect", "", "Unassigned", "", "", ""])
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def test_supplemental_batch_requires_approval_and_does_not_write_customers(client, session):
    admin = login(client, "admin@prosohm.com")
    client.get("/api/v1/sales/lookups", headers=admin)
    prepared = client.post(
        "/api/v1/sales/import-prep/dry-run",
        headers=admin,
        files={"workbook": ("sales_v18.xlsx", _workbook(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert prepared.status_code == 200
    batch_id = prepared.json()["batch"]["id"]
    assert prepared.json()["report"]["gate"]["eligible_inserts"] == 1
    assert client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/authorize",
        headers=admin,
        json={"scope": "new-records-only", "expected_inserts": 1, "statement": "Authorize new records only for this test."},
    ).status_code == 200
    assert client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/execute",
        headers=admin,
        json={"confirm": True},
    ).status_code == 200
    assert client.post(f"/api/v1/sales/import-prep/batches/{batch_id}/exceptions", headers=admin).json()["created"] == 1
    before_customers = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    before_batches = int(session.scalar(select(func.count()).select_from(SalesImportBatch)) or 0)
    blocked = client.post(f"/api/v1/sales/import-prep/batches/{batch_id}/supplemental", headers=admin)
    assert blocked.status_code == 409
    assert "APPROVED FOR FUTURE IMPORT" in blocked.json()["detail"]
    denied = client.post(
        f"/api/v1/sales/import-prep/batches/{batch_id}/supplemental",
        headers=login(client, "binil@prosohm.com"),
    )
    assert denied.status_code == 403
    held = client.get(
        "/api/v1/sales/import-prep/exceptions",
        headers=admin,
        params={"batch_id": batch_id, "account_id": "ACC-000231"},
    ).json()["exceptions"][0]
    classified = client.post(
        f"/api/v1/sales/import-prep/exceptions/{held['id']}/classify",
        headers=admin,
        json={"classification": "READY FOR FUTURE IMPORT", "notes": "Ready for a later decision, not an approval."},
    )
    assert classified.json()["readiness_status"] == "READY FOR FUTURE IMPORT"
    still_blocked = client.post(f"/api/v1/sales/import-prep/batches/{batch_id}/supplemental", headers=admin)
    assert still_blocked.status_code == 409
    assert "not approval" in still_blocked.json()["detail"]
    mappings = client.get("/api/v1/sales/import-prep/mappings", headers=admin, params={"batch_id": batch_id}).json()["mappings"]
    for source_value in ("New Prospect", "Unassigned"):
        mapping = next(row for row in mappings if row["source_value"] == source_value)
        decided = client.post(
            f"/api/v1/sales/import-prep/mappings/{mapping['id']}/decide",
            headers=admin,
            json={"decision": "KEEP UNMAPPED", "target_label": "", "notes": "Keep this source value unmapped for the supplemental batch."},
        )
        assert decided.status_code == 200
    approved = client.post(
        f"/api/v1/sales/import-prep/exceptions/{held['id']}/approve-future",
        headers=admin,
        json={"statement": "Approved for a future import only. Do not import it now."},
    )
    assert approved.json()["readiness_status"] == "APPROVED FOR FUTURE IMPORT"
    session.add(Customer(name="Already There", code="ACC-000231", website="https://other.example"))
    session.commit()
    report = client.post(f"/api/v1/sales/import-prep/batches/{batch_id}/supplemental", headers=admin)
    assert report.status_code == 200, report.text
    body = report.json()
    assert body["approved_accounts"] == 1
    assert body["eligible_accounts"] == 0
    assert body["excluded_accounts"] == 1
    assert body["import_executed"] is False
    assert "already exists" in body["excluded"][0]["reasons"][0]
    session.expire_all()
    assert session.scalar(select(Customer).where(Customer.name == "Held Supplemental")) is None
    assert int(session.scalar(select(func.count()).select_from(SalesImportBatch)) or 0) == before_batches + 1
    created = session.scalar(select(SalesImportBatch).where(SalesImportBatch.dry_run_status == "SUPPLEMENTAL_PREPARED"))
    assert created is not None
    assert created.import_executed is False
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before_customers + 1
