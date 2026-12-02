"""Default customer list hides archived rows. Delete stops when history exists."""

from datetime import date
from uuid import UUID

from sqlalchemy import func, select

from app.models.models import Customer, Project
from app.models.sales import (
    SalesAccountActivity,
    SalesAccountNote,
    SalesBulkOperation,
    SalesBulkOperationItem,
    SalesContact,
    SalesContactNote,
)
from tests.conftest import IDS, login


def test_archive_leaves_the_default_list_and_stays_searchable(client, session):
    admin = client.auth_headers
    designer = login(client, "binil@prosohm.com")
    before = int(session.scalar(select(func.count()).select_from(Customer)) or 0)

    created = client.post(
        "/api/v1/customers",
        headers=admin,
        json={"name": "Archive Lifecycle Co", "code": "ARCH-LIFE"},
    )
    assert created.status_code == 201, created.text
    customer_id = created.json()["id"]

    active = client.get("/api/v1/customers", headers=admin, params={"search": "ARCH-LIFE"})
    assert active.status_code == 200, active.text
    assert any(row["id"] == customer_id for row in active.json()["items"])

    archived = client.patch(
        f"/api/v1/customers/{customer_id}",
        headers=admin,
        json={"is_active": False},
    )
    assert archived.status_code == 200, archived.text
    assert archived.json()["is_active"] is False

    hidden = client.get("/api/v1/customers", headers=admin, params={"search": "ARCH-LIFE"})
    assert all(row["id"] != customer_id for row in hidden.json()["items"])

    found = client.get(
        "/api/v1/customers",
        headers=admin,
        params={"search": "ARCH-LIFE", "is_active": False},
    )
    assert any(row["id"] == customer_id for row in found.json()["items"])

    restored = client.patch(
        f"/api/v1/customers/{customer_id}",
        headers=admin,
        json={"is_active": True},
    )
    assert restored.status_code == 200, restored.text
    visible = client.get("/api/v1/customers", headers=admin, params={"search": "ARCH-LIFE"})
    assert any(row["id"] == customer_id for row in visible.json()["items"])

    denied = client.delete(f"/api/v1/customers/{customer_id}", headers=designer)
    assert denied.status_code == 403

    removed = client.delete(f"/api/v1/customers/{customer_id}", headers=admin)
    assert removed.status_code == 204, removed.text
    after = client.get("/api/v1/customers", headers=admin, params={"search": "ARCH-LIFE", "include_inactive": True})
    assert all(row["id"] != customer_id for row in after.json()["items"])
    assert int(session.scalar(select(func.count()).select_from(Customer)) or 0) == before


def test_delete_is_blocked_when_a_sales_profile_or_quote_exists(client, session):
    admin = client.auth_headers
    account = client.post(
        "/api/v1/customers",
        headers=admin,
        json={"name": "Profile Blocks Delete", "code": "PROF-BLOCK"},
    ).json()
    profile = client.post(f"/api/v1/sales/profiles/{account['id']}", headers=admin, json={})
    assert profile.status_code == 201, profile.text

    blocked = client.get(f"/api/v1/customers/{account['id']}/delete-check", headers=admin)
    assert blocked.status_code == 200, blocked.text
    body = blocked.json()
    assert body["can_delete"] is False
    assert any("sales profile" in item for item in body["blockers"])

    refused = client.delete(f"/api/v1/customers/{account['id']}", headers=admin)
    assert refused.status_code == 422, refused.text
    assert "sales profile" in refused.text

    still_there = session.get(Customer, UUID(account["id"]))
    assert still_there is not None

    from app.db.phase23_finance_team_scope_schema_sync import ensure_corporate_shared_services_team

    team = ensure_corporate_shared_services_team(session)
    session.commit()
    quoted = client.post(
        "/api/v1/customers",
        headers=admin,
        json={"name": "Quote Blocks Delete", "code": "QUOTE-BLOCK"},
    )
    assert quoted.status_code == 201, quoted.text
    quoted_id = quoted.json()["id"]
    quote = client.post(
        "/api/v1/finance/quotes/manual",
        headers=admin,
        json={
            "team_id": str(team.id),
            "customer_id": quoted_id,
            "tool_number": "DEL-BLOCK",
            "quoted_revenue": "100.00",
            "external_quote_number": "QT-DEL-BLOCK",
            "currency_code": "INR",
            "quoted_date": "2026-07-01",
            "create_project": False,
        },
    )
    assert quote.status_code == 200, quote.text
    finance_block = client.get(f"/api/v1/customers/{quoted_id}/delete-check", headers=admin)
    assert finance_block.status_code == 200, finance_block.text
    assert finance_block.json()["can_delete"] is False
    assert any("finance quote" in item for item in finance_block.json()["blockers"])


def _open_customer(client, admin, code: str) -> str:
    created = client.post(
        "/api/v1/customers",
        headers=admin,
        json={"name": code, "code": code},
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _assert_delete_blocked(client, admin, customer_id: str, needle: str) -> None:
    checked = client.get(f"/api/v1/customers/{customer_id}/delete-check", headers=admin)
    assert checked.status_code == 200, checked.text
    body = checked.json()
    assert body["can_delete"] is False
    assert any(needle in item for item in body["blockers"])
    refused = client.delete(f"/api/v1/customers/{customer_id}", headers=admin)
    assert refused.status_code == 422, refused.text
    assert needle in refused.text


def test_child_customer_blocks_delete(client, session):
    admin = client.auth_headers
    parent_id = _open_customer(client, admin, "CHILD-BLOCK")
    child_id = _open_customer(client, admin, "CHILD-BLOCK-2")
    child = session.get(Customer, UUID(child_id))
    child.parent_customer_id = UUID(parent_id)
    session.commit()
    _assert_delete_blocked(client, admin, parent_id, "child customer")


def test_end_customer_project_blocks_delete(client, session):
    admin = client.auth_headers
    billing_id = _open_customer(client, admin, "BILL-OWNER")
    end_id = _open_customer(client, admin, "END-CUST")
    session.add(
        Project(
            tool_number="END-CUST-TOOL",
            part_description="Uses the end customer",
            customer_id=UUID(billing_id),
            end_customer_id=UUID(end_id),
        )
    )
    session.commit()
    _assert_delete_blocked(client, admin, end_id, "end customer")


def test_sales_contact_blocks_delete(client, session):
    admin = client.auth_headers
    customer_id = _open_customer(client, admin, "CONTACT-BLOCK")
    session.add(SalesContact(customer_id=UUID(customer_id), first_name="Ada"))
    session.commit()
    _assert_delete_blocked(client, admin, customer_id, "sales contact")


def test_sales_activity_blocks_delete(client, session):
    admin = client.auth_headers
    customer_id = _open_customer(client, admin, "ACTIVITY-BLOCK")
    session.add(
        SalesAccountActivity(
            customer_id=UUID(customer_id),
            activity_type="call",
            activity_on=date(2026, 7, 1),
            summary="Called the account",
        )
    )
    session.commit()
    _assert_delete_blocked(client, admin, customer_id, "sales activit")


def test_sales_note_blocks_delete(client, session):
    admin = client.auth_headers
    customer_id = _open_customer(client, admin, "NOTE-BLOCK")
    session.add(
        SalesAccountNote(
            customer_id=UUID(customer_id),
            author_id=IDS["user_admin"],
            body="Account note",
        )
    )
    session.commit()
    _assert_delete_blocked(client, admin, customer_id, "sales note")


def test_sales_contact_note_blocks_delete(client, session):
    admin = client.auth_headers
    customer_id = _open_customer(client, admin, "CNOTE-BLOCK")
    contact = SalesContact(customer_id=UUID(customer_id), first_name="Grace")
    session.add(contact)
    session.flush()
    session.add(
        SalesContactNote(
            contact_id=contact.id,
            customer_id=UUID(customer_id),
            author_id=IDS["user_admin"],
            body="Contact note",
        )
    )
    session.commit()
    _assert_delete_blocked(client, admin, customer_id, "sales contact note")


def test_sales_bulk_change_blocks_delete(client, session):
    admin = client.auth_headers
    customer_id = _open_customer(client, admin, "BULK-BLOCK")
    operation = SalesBulkOperation(actor_id=IDS["user_admin"], operation="owner")
    session.add(operation)
    session.flush()
    session.add(SalesBulkOperationItem(operation_id=operation.id, customer_id=UUID(customer_id)))
    session.commit()
    _assert_delete_blocked(client, admin, customer_id, "sales bulk-change")
