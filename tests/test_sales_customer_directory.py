"""Sales customer directory stays on the canonical customer master."""

import json

from app.models.models import User
from app.services.sales_customer_directory_service import normalize_external_url
from tests.conftest import IDS, login


def _customer(client, headers, name, **extra):
    body = {"name": name, "contact_name": extra.pop("contact_name", None)}
    body.update(extra)
    return client.post("/api/v1/sales/customers", headers=headers, json={key: value for key, value in body.items() if value is not None})


def test_external_links_accept_bare_domains_and_reject_unsafe_schemes():
    assert normalize_external_url("prosohm.example") == "https://prosohm.example"
    assert normalize_external_url("https://www.linkedin.com/company/prosohm").endswith("/prosohm")
    try:
        normalize_external_url("javascript:alert(1)")
    except Exception as exc:
        assert "valid" in str(exc).lower()
    else:
        raise AssertionError("unsafe scheme was accepted")


def test_readonly_user_cannot_view_the_directory(client):
    headers = login(client, "readonly@prosohm.com")
    denied = client.get("/api/v1/sales/customers", headers=headers)
    assert denied.status_code == 403


def test_existing_customers_stay_grouped_and_searchable(client, auth_headers, session):
    created = _customer(
        client, auth_headers, "Zeta Mills",
        website="zeta.example", linkedin_url="linkedin.com/company/zeta",
        country="India", state="Tamil Nadu", city="Coimbatore",
        contact_name="Ada Lovelace", contact_email="ada.zeta@example.com", contact_title="Buyer",
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["classification"] == "existing"
    assert body["website"] == "https://zeta.example"
    assert body["linkedin_url"] == "https://linkedin.com/company/zeta"
    assert body["primary_contact_name"] == "Ada Lovelace"
    existing = client.get(f"/api/v1/sales/customers/{IDS['customer']}", headers=auth_headers)
    assert existing.status_code == 200
    assert any(project["tool_number"] == "T-100" for project in existing.json()["projects"])

    inactive = _customer(client, auth_headers, "Alpha Dormant")
    assert inactive.status_code == 201
    parked = client.patch(f"/api/v1/sales/customers/{inactive.json()['id']}", headers=auth_headers, json={"is_active": False})
    assert parked.status_code == 200

    duplicate = _customer(client, auth_headers, "zeta mills")
    assert duplicate.status_code == 422

    listed = client.get("/api/v1/sales/customers", headers=auth_headers, params={"status": "all", "page_size": 100, "sort": "name"})
    assert listed.status_code == 200, listed.text
    names = [item["name"] for item in listed.json()["items"]]
    assert names.index("Zeta Mills") < names.index("Alpha Dormant")
    assert all(item["classification"] == "existing" for item in listed.json()["items"])

    by_site = client.get("/api/v1/sales/customers", headers=auth_headers, params={"search": "zeta.example"})
    assert by_site.json()["total"] == 1
    by_contact = client.get("/api/v1/sales/customers", headers=auth_headers, params={"search": "Ada Lovelace"})
    assert any(item["name"] == "Zeta Mills" for item in by_contact.json()["items"])
    by_id = client.get("/api/v1/sales/customers", headers=auth_headers, params={"search": body["id"], "status": "all"})
    assert by_id.status_code == 200
    assert [item["name"] for item in by_id.json()["items"]] == ["Zeta Mills"]
    dated = _customer(client, auth_headers, "Dated Mills", customer_since="2020-06-15")
    assert dated.status_code == 201, dated.text
    in_window = client.get(
        "/api/v1/sales/customers",
        headers=auth_headers,
        params={"search": "Dated Mills", "since_from": "2020-01-01", "since_to": "2020-12-31"},
    )
    assert in_window.json()["total"] == 1
    outside = client.get(
        "/api/v1/sales/customers",
        headers=auth_headers,
        params={"search": "Dated Mills", "since_from": "2021-01-01"},
    )
    assert outside.json()["total"] == 0
    bad_owner = client.get("/api/v1/sales/customers", headers=auth_headers, params={"owner_user_id": "not-a-uuid"})
    assert bad_owner.status_code == 422
    missing = client.get("/api/v1/sales/customers", headers=auth_headers, params={"missing_linkedin": True, "search": "Alpha Dormant", "status": "all"})
    assert missing.json()["total"] == 1

    second = client.post(
        f"/api/v1/sales/customers/{body['id']}/contacts",
        headers=auth_headers,
        json={"name": "Grace Hopper", "email": "grace.zeta@example.com"},
    )
    assert second.status_code == 201
    primary = client.patch(
        f"/api/v1/sales/customers/{body['id']}/contacts/{second.json()['contacts'][-1]['id']}",
        headers=auth_headers,
        json={"is_primary": True},
    )
    assert primary.json()["primary_contact_name"] == "Grace Hopper"
    removed = client.post(
        f"/api/v1/sales/customers/{body['id']}/contacts/{second.json()['contacts'][-1]['id']}/deactivate",
        headers=auth_headers,
    )
    assert removed.status_code == 200
    assert all(contact["name"] != "Grace Hopper" for contact in removed.json()["contacts"])

    noted = client.post(f"/api/v1/sales/customers/{body['id']}/notes", headers=auth_headers, json={"body": "Asked for the annual schedule."})
    assert noted.status_code == 201
    assert noted.json()["account_notes"][0]["body"] == "Asked for the annual schedule."

    owned = client.patch(
        f"/api/v1/sales/customers/{body['id']}",
        headers=auth_headers,
        json={"owner_user_id": str(IDS["user_admin"])},
    )
    assert owned.status_code == 200
    assert any("owner changed" in item["body"].lower() for item in owned.json()["account_notes"])

    user = session.query(User).filter_by(email="readonly@prosohm.com").one()
    user.special_permissions = json.dumps(["view_sales_profile"])
    session.commit()
    view_headers = login(client, "readonly@prosohm.com")
    visible = client.get("/api/v1/sales/customers", headers=view_headers)
    assert visible.status_code == 200
    blocked = client.post("/api/v1/sales/customers", headers=view_headers, json={"name": "Should Not Create"})
    assert blocked.status_code == 403


def test_directory_pagination_does_not_repeat_rows(client, auth_headers):
    for index in range(26):
        created = _customer(client, auth_headers, f"Page Customer {index:02d}")
        assert created.status_code == 201, created.text
    first = client.get("/api/v1/sales/customers", headers=auth_headers, params={"search": "Page Customer", "page_size": 25, "page": 1})
    second = client.get("/api/v1/sales/customers", headers=auth_headers, params={"search": "Page Customer", "page_size": 25, "page": 2})
    assert first.json()["total"] == 26
    assert len(first.json()["items"]) == 25
    assert len(second.json()["items"]) == 1
    assert first.json()["items"][0]["id"] != second.json()["items"][0]["id"]


def test_owner_search_rejects_inactive_users_and_contact_fields_save(client, auth_headers, session):
    owners = client.get("/api/v1/sales/customers/owners", headers=auth_headers, params={"search": "System Admin"})
    assert owners.status_code == 200, owners.text
    assert any(item["label"] == "System Admin" for item in owners.json()["items"])
    created = _customer(client, auth_headers, "Owned Mills", contact_name="Ada Example", contact_email="ada.owned@example.com")
    assert created.status_code == 201, created.text
    customer_id = created.json()["id"]
    contact_id = created.json()["contacts"][0]["id"]
    assigned = client.patch(
        f"/api/v1/sales/customers/{customer_id}",
        headers=auth_headers,
        json={"owner_user_id": str(IDS["user_admin"])},
    )
    assert assigned.status_code == 200
    assert assigned.json()["owner_name"] == "System Admin"
    listed = client.get("/api/v1/sales/customers", headers=auth_headers, params={"owner_user_id": str(IDS["user_admin"]), "search": "Owned Mills"})
    assert listed.json()["total"] == 1
    manager = session.get(User, IDS["user_pm"])
    manager.is_active = False
    session.commit()
    rejected = client.patch(
        f"/api/v1/sales/customers/{customer_id}",
        headers=auth_headers,
        json={"owner_user_id": str(IDS["user_pm"])},
    )
    assert rejected.status_code == 422
    edited = client.patch(
        f"/api/v1/sales/customers/{customer_id}/contacts/{contact_id}",
        headers=auth_headers,
        json={
            "name": "Ada Edited",
            "job_title": "Buyer",
            "email": "ada.edited@example.com",
            "phone": "9000000099",
            "linkedin_url": "linkedin.com/in/ada-edited",
        },
    )
    assert edited.status_code == 200, edited.text
    saved = edited.json()["contacts"][0]
    assert saved["name"] == "Ada Edited"
    assert saved["job_title"] == "Buyer"
    assert saved["email"] == "ada.edited@example.com"
    assert saved["phone"] == "9000000099"
    assert saved["linkedin_url"] == "https://linkedin.com/in/ada-edited"
    assert saved["is_primary"] is True
