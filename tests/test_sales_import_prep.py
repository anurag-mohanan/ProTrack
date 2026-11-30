"""Sales workbook dry run. Customers are not created."""

from __future__ import annotations

import io
from pathlib import Path

from openpyxl import Workbook
from sqlalchemy import func, select

from app.models.models import Customer
from tests.conftest import login

SOURCE = Path(r"C:\Users\anumoh\Downloads\Prosohm_Global_Sales_Database_v62_Repaired.xlsx")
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
]


def _workbook(rows: list[list[object]], sheet: str = "Company Discovery") -> bytes:
    book = Workbook()
    worksheet = book.active
    worksheet.title = sheet
    worksheet.append(HEADERS)
    for row in rows:
        worksheet.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _post(client, headers, content: bytes, name: str = "Prosohm_Global_Sales_Database_v62_sample.xlsx", worksheet: str | None = None):
    data = {} if worksheet is None else {"worksheet": worksheet}
    return client.post(
        "/api/v1/sales/import-prep/dry-run",
        headers=headers,
        files={"workbook": (name, content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data=data,
    )


def test_designer_cannot_prepare_an_import(client):
    response = client.get("/api/v1/sales/import-prep/mapping", headers=login(client, "binil@prosohm.com"))
    assert response.status_code == 403


def test_dry_run_preserves_ids_and_does_not_write_customers(client, session):
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    session.add(
        Customer(name="Existing Tool", code="ACC-000010", website="https://example.com", country="Canada")
    )
    session.commit()
    content = _workbook(
        [
            ["ACC-000001", "New Tooling Co", "https://new.example", "Canada", "Ontario", "Windsor", "CAD", "", "", "", "", ""],
            ["ACC-000001", "New Tooling Co copy", "https://new.example", "Canada", "Ontario", "Windsor", "CAD", "", "", "", "", ""],
            ["ACC-000002", "", "https://missing.example", "Canada", "", "", "CAD", "", "", "", "", ""],
            [1, "Numeric ID", "https://numeric.example", "Canada", "", "", "CAD", "", "", "", "", ""],
            ["ACC-12", "Short ID", "https://short.example", "Canada", "", "", "CAD", "", "", "", "", ""],
            ["ACC-000020", "Self Parent", "https://self.example", "Canada", "", "", "CAD", "", "", "", "ACC-000020", "Self Parent"],
            ["ACC-000021", "Cycle A", "https://cycle.example", "Canada", "", "", "CAD", "", "", "", "ACC-000022", "Cycle B"],
            ["ACC-000022", "Cycle B", "https://cycle.example", "Canada", "", "", "CAD", "", "", "", "ACC-000021", "Cycle A"],
            ["ACC-000023", "Missing Parent", "https://missing-parent.example", "Canada", "", "", "CAD", "", "", "", "ACC-000099", "Nobody"],
            ["ACC-000010", "Existing Tool", "https://example.com", "Canada", "", "", "CAD", "", "", "", "", ""],
            ["ACC-000024", "Existing Tool", "https://other.example", "Canada", "", "", "CAD", "", "", "", "", ""],
            ["ACC-000025", "Domain Twin", "not a url", "Canada", "", "", "dollars", "Unknown Status", "Unknown Type", "Nobody Owner", "", ""],
            ["ACC-000030", "Clean Tooling Co", "https://clean.example", "Canada", "Ontario", "Windsor", "CAD", "", "", "", "", ""],
        ]
    )
    admin = login(client, "admin@prosohm.com")
    response = _post(client, admin, content)
    assert response.status_code == 200
    body = response.json()
    assert body["customer_count_unchanged"] is True
    assert body["batch"]["import_executed"] is False
    assert body["batch"]["dry_run_status"] == "DRY_RUN_COMPLETE"
    assert body["batch"]["source_version"] == "v62"
    report = body["report"]
    assert report["live_write"] is False
    by_row = {row["row_number"]: row for row in report["records"]}
    assert by_row[2]["account_id"] == "ACC-000001"
    assert by_row[2]["classification"] == "INVALID RECORD"
    assert "ACC-000001" in report["id_integrity"]["duplicate_ids"]
    assert by_row[5]["account_id"] == "1"
    assert by_row[5]["classification"] == "INVALID RECORD"
    assert by_row[6]["account_id"] == "ACC-12"
    assert by_row[7]["classification"] == "INVALID RECORD"
    assert any("own parent" in error for error in by_row[7]["errors"])
    assert any("circular" in error for error in by_row[8]["errors"])
    assert any("not in this workbook" in error for error in by_row[10]["errors"])
    assert by_row[11]["classification"] == "EXISTING RECORD"
    assert by_row[11]["account_id"] == "ACC-000010"
    assert by_row[12]["classification"] == "POTENTIAL DUPLICATE"
    assert by_row[14]["account_id"] == "ACC-000030"
    assert by_row[14]["classification"] == "NEW RECORD"
    listed = client.get("/api/v1/sales/import-prep/batches", headers=admin)
    assert listed.status_code == 200
    assert listed.json()["batches"][0]["id"] == body["batch"]["id"]
    detail = client.get(f"/api/v1/sales/import-prep/batches/{body['batch']['id']}", headers=admin)
    assert detail.status_code == 200
    assert detail.json()["report"]["records"][0]["account_id"] == "ACC-000001"
    wrong_sheet = _post(client, admin, content, worksheet="Trade Shows")
    assert wrong_sheet.status_code == 422
    after = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    assert after == before + 1


def test_repaired_sales_workbook_dry_run_does_not_write_customers(client, session):
    if not SOURCE.is_file():
        return
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    admin = login(client, "admin@prosohm.com")
    response = _post(client, admin, SOURCE.read_bytes(), name=SOURCE.name)
    assert response.status_code == 200
    body = response.json()
    assert body["batch"]["import_executed"] is False
    assert body["batch"]["source_version"] == "v62"
    assert body["report"]["source"]["worksheet"] == "Company Discovery"
    assert body["report"]["summary"]["source_records"] > 900
    first = next(row for row in body["report"]["records"] if row["account_id"] == "ACC-000001")
    assert first["account_id"] == "ACC-000001"
    assert first["company_name"] == "Sybridge Technologies Canada Inc-MIS"
    after = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    assert after == before
