"""Full-universe import inserts missing Account IDs and does not change existing customers."""

from __future__ import annotations

import io

from openpyxl import Workbook
from sqlalchemy import func, select

from app.models.models import Customer
from app.models.sales_import import SalesAccountSource
from tests.conftest import login

HEADERS = [
    "Account ID", "Company Name", "Website", "Country", "State / Province", "City",
    "Account Currency", "Relationship Status", "Account Type", "Account Owner",
    "Parent Account ID", "Parent Account Name", "Sales Team Account Notes / Restrictions",
]


def _book(rows: list[list[object]]) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Company Discovery"
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _post(client, headers, content: bytes, path: str):
    return client.post(
        path,
        headers=headers,
        files={"workbook": ("sales_v18_full.xlsx", content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )


def test_full_import_inserts_unqualified_accounts_and_keeps_existing_rows(client, session):
    admin = login(client, "admin@prosohm.com")
    client.get("/api/v1/sales/lookups", headers=admin)
    existing = Customer(name="Existing Tool", code="ACC-000310", website="https://existing.example", country="Canada")
    collision = Customer(name="Original Name", code="ACC-000311", website="https://collision.example")
    session.add_all([existing, collision])
    session.commit()
    existing_id = existing.id
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)
    content = _book([
        ["ACC-000310", "Existing Tool", "https://existing.example", "Canada", "", "", "CAD", "", "", "", "", "", ""],
        ["ACC-000311", "Different Name", "https://other.example", "Canada", "", "", "CAD", "", "", "", "", "", ""],
        ["ACC-000312", "Shared Domain A", "https://shared.example", "Canada", "", "", "CAD", "New Prospect", "Operating Unit", "Unassigned", "NONE", "", ""],
        ["ACC-000313", "Shared Domain B", "https://shared.example", "Canada", "", "", "CAD", "", "", "", "Official website confirms mold design and manufacturing for automotive tooling programs", "Parent Co", ""],
        ["ACC-000312", "Duplicate ID", "https://dup.example", "Canada", "", "", "CAD", "", "", "", "", "", ""],
        ["ACC-12", "Bad ID", "https://bad.example", "Canada", "", "", "CAD", "", "", "", "", "", ""],
    ])
    denied = _post(client, login(client, "binil@prosohm.com"), content, "/api/v1/sales/import-prep/full-universe")
    assert denied.status_code == 403
    preview = _post(client, admin, content, "/api/v1/sales/import-prep/full-universe/preview")
    assert preview.status_code == 200
    assert preview.json()["customer_count_unchanged"] is True
    assert preview.json()["expected_inserts"] == 1
    executed = _post(client, admin, content, "/api/v1/sales/import-prep/full-universe")
    assert executed.status_code == 200, executed.text
    body = executed.json()
    assert body["inserted"] == 1
    assert body["existing_skipped"] == 1
    assert body["id_collisions"] == 1
    assert body["failed"] == 3
    assert body["updated"] == 0
    assert body["customer_count_after"] == before + 1
    session.expire_all()
    kept = session.get(Customer, existing_id)
    assert kept.name == "Existing Tool"
    assert kept.website == "https://existing.example"
    assert session.get(Customer, collision.id).name == "Original Name"
    created = session.scalar(select(Customer).where(Customer.code == "ACC-000313"))
    assert created is not None
    assert created.name == "Shared Domain B"
    assert session.scalar(select(Customer).where(Customer.code == "ACC-000312")) is None
    source = session.scalar(select(SalesAccountSource).where(SalesAccountSource.account_id == "ACC-000313"))
    assert source is not None
    assert source.source_parent_account_id.startswith("Official website confirms mold design")
    assert len(source.source_parent_account_id) > 40
    assert source.parent_status == "NOT_LINKED"
    assert created.parent_customer_id is None
    assert "duplicate warning" in source.review_flags
    again = _post(client, admin, content, "/api/v1/sales/import-prep/full-universe")
    assert again.status_code == 200
    assert again.json()["inserted"] == 0
    assert again.json()["existing_skipped"] == 2
    session.expire_all()
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before + 1
