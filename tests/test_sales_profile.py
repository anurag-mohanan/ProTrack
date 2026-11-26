"""Phase B sales profile: one profile per existing customer, no new account id."""

import json
import uuid

from sqlalchemy import func, select, text

from app.core.access_control import (
    SPECIAL_CONFIGURE_SALES_LOOKUPS,
    SPECIAL_VIEW_SALES_PROFILE,
    default_special_permissions_for_role,
)
from app.core.security import hash_password
from app.db.phase114_sales_profile_schema_sync import ensure_phase114_sales_profile_foundation
from app.models.enums import UserType
from app.models.finance import Quote
from app.models.models import Activity, Customer, Project, User
from app.models.sales import CustomerSalesProfile, SalesAccountType
from tests.conftest import DEFAULT_PASSWORD, IDS, login


def _customer_columns(engine) -> set[str]:
    with engine.connect() as connection:
        rows = connection.execute(text("PRAGMA table_info(customers)")).fetchall()
    return {row[1] for row in rows}


def test_sales_schema_does_not_touch_customer_identity(client, test_engine, test_session_factory):
    before_columns = _customer_columns(test_engine)
    session = test_session_factory()
    customer = session.get(Customer, IDS["customer"])
    project = session.get(Project, IDS["project"])
    quote_count = session.scalar(select(func.count()).select_from(Quote))
    original = (customer.id, customer.name, customer.code, customer.notes, project.customer_id)
    session.close()

    ensure_phase114_sales_profile_foundation(test_engine)
    ensure_phase114_sales_profile_foundation(test_engine)

    assert _customer_columns(test_engine) == before_columns
    assert "account_type_id" not in before_columns
    session = test_session_factory()
    customer = session.get(Customer, IDS["customer"])
    project = session.get(Project, IDS["project"])
    assert (customer.id, customer.name, customer.code, customer.notes, project.customer_id) == original
    assert session.scalar(select(func.count()).select_from(Quote)) == quote_count
    assert session.scalar(select(func.count()).select_from(SalesAccountType)) == 7
    assert session.scalar(select(func.count()).select_from(CustomerSalesProfile)) == 0
    research = session.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name='company_research'")
    ).fetchone()
    assert research is None
    session.close()
    assert client.get("/api/v1/customers", headers=client.auth_headers).status_code == 200


def test_sales_profile_links_to_existing_customer_and_is_audited(client, test_session_factory):
    headers = client.auth_headers
    lookups = client.get("/api/v1/sales/lookups", headers=headers)
    assert lookups.status_code == 200
    account_type = next(row for row in lookups.json()["account_types"] if row["code"] == "existing_customer")
    relationship = next(row for row in lookups.json()["relationship_statuses"] if row["code"] == "active")
    priority = next(row for row in lookups.json()["priorities"] if row["code"] == "high")

    session = test_session_factory()
    customer = session.get(Customer, IDS["customer"])
    before = (customer.id, customer.name, customer.notes)
    session.close()

    created = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=headers,
        json={
            "account_type_id": account_type["id"],
            "relationship_status_id": relationship["id"],
            "priority_id": priority["id"],
            "owner_user_id": str(IDS["user_admin"]),
            "notes": "Call the tooling manager next month.",
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["customer_id"] == str(IDS["customer"])
    assert body["customer_name"] == "Prosohm Test Customer"
    assert body["profile"]["profile_status"] == "created"
    assert body["profile"]["account_type_name"] == "Existing Customer"
    assert body["profile"]["owner_name"] == "System Admin"
    assert "id" not in body["profile"] or body["profile"].get("customer_id") == str(IDS["customer"])

    duplicate = client.post(f"/api/v1/sales/profiles/{IDS['customer']}", headers=headers, json={})
    assert duplicate.status_code == 409

    missing = client.post(f"/api/v1/sales/profiles/{uuid.uuid4()}", headers=headers, json={})
    assert missing.status_code == 404

    session = test_session_factory()
    customer = session.get(Customer, IDS["customer"])
    project = session.get(Project, IDS["project"])
    assert (customer.id, customer.name, customer.notes) == before
    assert project.customer_id == IDS["customer"]
    activity = session.scalar(
        select(Activity)
        .where(Activity.entity_id == IDS["customer"], Activity.module == "sales")
        .order_by(Activity.created_at.desc())
    )
    assert activity is not None
    assert activity.user_id == IDS["user_admin"]
    assert activity.created_at is not None
    payload = json.loads(activity.new_value)
    assert payload["event"] == "sales_profile_created"
    assert payload["customer_id"] == str(IDS["customer"])
    assert payload["notes"] == "Call the tooling manager next month."
    session.close()

    updated = client.patch(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=headers,
        json={"notes": "Updated sales note", "priority_id": next(row["id"] for row in lookups.json()["priorities"] if row["code"] == "strategic")},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["profile"]["notes"] == "Updated sales note"
    assert updated.json()["profile"]["priority_name"] == "Strategic"

    session = test_session_factory()
    customer = session.get(Customer, IDS["customer"])
    assert customer.notes == before[2]
    rows = session.scalars(
        select(Activity).where(Activity.entity_id == IDS["customer"], Activity.module == "sales")
    ).all()
    created_row = next(row for row in rows if json.loads(row.new_value)["event"] == "sales_profile_created")
    updated_row = next(row for row in rows if json.loads(row.new_value)["event"] == "sales_profile_updated")
    assert created_row.user_id == IDS["user_admin"]
    assert created_row.created_at is not None
    assert updated_row.user_id == IDS["user_admin"]
    payload = json.loads(updated_row.new_value)
    previous = json.loads(updated_row.old_value)
    note_change = next(change for change in payload["changes"] if change["field"] == "notes")
    assert note_change["previous"] == "Call the tooling manager next month."
    assert note_change["new"] == "Updated sales note"
    assert previous["priority"] == "High"
    assert payload["priority"] == "Strategic"
    session.close()


def test_sales_permissions_are_enforced_and_customer_writes_stay_admin(client, test_session_factory):
    designer = login(client, "binil@prosohm.com")
    assert client.get(f"/api/v1/sales/profiles/{IDS['customer']}", headers=designer).status_code == 403
    assert client.get("/api/v1/customers", headers=designer).status_code == 403

    session = test_session_factory()
    viewer = User(
        id=uuid.uuid4(),
        role_id=IDS["role_designer"],
        email="sales.view@prosohm.com",
        password_hash=hash_password(DEFAULT_PASSWORD),
        first_name="Sales",
        last_name="Viewer",
        is_active=True,
        special_permissions=json.dumps([SPECIAL_VIEW_SALES_PROFILE]),
    )
    assigner = User(
        id=uuid.uuid4(),
        role_id=IDS["role_designer"],
        email="sales.assign@prosohm.com",
        password_hash=hash_password(DEFAULT_PASSWORD),
        first_name="Sales",
        last_name="Assigner",
        is_active=True,
        special_permissions=json.dumps(["view_sales_profile", "assign_sales_owner"]),
    )
    virtual = User(
        id=uuid.uuid4(),
        role_id=IDS["role_designer"],
        email="shared.seat@prosohm.com",
        password_hash=hash_password(DEFAULT_PASSWORD),
        first_name="Shared",
        last_name="Seat",
        is_active=True,
        user_type=UserType.virtual,
    )
    session.add_all([viewer, assigner, virtual])
    session.commit()
    virtual_id = str(virtual.id)
    session.close()

    view_headers = login(client, "sales.view@prosohm.com")
    assert client.get("/api/v1/customers", headers=view_headers).status_code == 200
    assert client.post("/api/v1/customers", headers=view_headers, json={"name": "Should Fail"}).status_code == 403
    assert client.post(f"/api/v1/sales/profiles/{IDS['customer']}", headers=view_headers, json={}).status_code == 403

    admin = client.auth_headers
    created = client.post(f"/api/v1/sales/profiles/{IDS['customer']}", headers=admin, json={})
    assert created.status_code == 201

    assign_headers = login(client, "sales.assign@prosohm.com")
    denied = client.patch(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=assign_headers,
        json={"notes": "not allowed"},
    )
    assert denied.status_code == 403
    assigned = client.patch(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=assign_headers,
        json={"owner_user_id": str(IDS["user_binil"])},
    )
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["profile"]["owner_name"] == "Binil JR"

    virtual_owner = client.patch(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=admin,
        json={"owner_user_id": virtual_id},
    )
    assert virtual_owner.status_code == 422

    added = client.post(
        "/api/v1/sales/lookups/account-types",
        headers=admin,
        json={"name": "Distributor"},
    )
    assert added.status_code == 201, added.text
    denied_lookup = client.post(
        "/api/v1/sales/lookups/priorities",
        headers=view_headers,
        json={"name": "Urgent"},
    )
    assert denied_lookup.status_code == 403
    sales_specials = set(default_special_permissions_for_role("Director of Sales"))
    assert SPECIAL_VIEW_SALES_PROFILE in sales_specials
    assert "assign_sales_owner" in sales_specials
    assert SPECIAL_CONFIGURE_SALES_LOOKUPS not in sales_specials
    assert SPECIAL_VIEW_SALES_PROFILE in default_special_permissions_for_role("Managing Director")
    assert "edit_sales_profile" not in default_special_permissions_for_role("Managing Director")
    assert SPECIAL_VIEW_SALES_PROFILE not in default_special_permissions_for_role("Engineering Manager")
    assert SPECIAL_CONFIGURE_SALES_LOOKUPS in default_special_permissions_for_role("Admin")


def test_customer_list_keeps_customers_without_a_profile_and_filters_the_rest(client):
    headers = client.auth_headers
    other = client.post(
        "/api/v1/customers",
        headers=headers,
        json={"name": "No Sales Profile Co", "code": "NOSP"},
    )
    assert other.status_code == 201, other.text
    lookups = client.get("/api/v1/sales/lookups", headers=headers).json()
    account_type = next(row for row in lookups["account_types"] if row["code"] == "prospect")
    created = client.post(
        f"/api/v1/sales/profiles/{IDS['customer']}",
        headers=headers,
        json={"account_type_id": account_type["id"]},
    )
    assert created.status_code == 201, created.text

    unfiltered = client.get("/api/v1/customers?page_size=100", headers=headers)
    assert unfiltered.status_code == 200
    names = {row["name"] for row in unfiltered.json()["items"]}
    assert "Prosohm Test Customer" in names
    assert "No Sales Profile Co" in names

    filtered = client.get(
        f"/api/v1/customers?sales_account_type_id={account_type['id']}&page_size=100",
        headers=headers,
    )
    assert filtered.status_code == 200
    filtered_names = {row["name"] for row in filtered.json()["items"]}
    assert filtered_names == {"Prosohm Test Customer"}

    search = client.get("/api/v1/customers?search=NOSP", headers=headers)
    assert search.status_code == 200
    assert {row["code"] for row in search.json()["items"]} == {"NOSP"}
