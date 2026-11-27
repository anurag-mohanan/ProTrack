"""Authenticated PostgreSQL workflow. Run only with DATABASE_URL set to protrack_app."""

from __future__ import annotations

import json
import os
import uuid
from datetime import date, timedelta
from uuid import UUID

TENANT_A = UUID("11111111-1111-4111-8111-111111111111")
TENANT_B = UUID("22222222-2222-4222-8222-222222222222")
PASSWORD = "Phase4Pass!"


def _seed() -> None:
    from app.core.request_context import set_tenant_id
    from app.core.security import hash_password
    from app.db.pg_rls import sync_session_rls
    from app.db.session import SessionLocal
    from app.models.commercial import Tenant
    from app.models.models import Role, User

    db = SessionLocal()
    try:
        set_tenant_id(TENANT_A)
        if db.get(Tenant, TENANT_A) is None:
            db.add(Tenant(id=TENANT_A, slug="phase4-a", name="Phase4 A", edition="enterprise", is_active=True))
        if db.get(Tenant, TENANT_B) is None:
            db.add(Tenant(id=TENANT_B, slug="phase4-b", name="Phase4 B", edition="enterprise", is_active=True))
        db.commit()
        for tenant, email, active in (
            (TENANT_A, "phase4-a@example.com", True),
            (TENANT_B, "phase4-b@example.com", True),
            (TENANT_A, "phase4-inactive@example.com", False),
        ):
            set_tenant_id(tenant)
            sync_session_rls(db)
            existing = db.query(User).filter(User.email == email).one_or_none()
            if existing is not None:
                continue
            role = db.query(Role).filter(Role.name == "Admin").one_or_none()
            if role is None:
                role = Role(name="Admin", description="phase4", is_active=True)
                db.add(role)
                db.flush()
            db.add(
                User(
                    email=email,
                    password_hash=hash_password(PASSWORD),
                    first_name="Phase",
                    last_name="Four",
                    role_id=role.id,
                    is_active=active,
                )
            )
            db.commit()
    finally:
        db.close()


def _rows(body):
    if isinstance(body, dict) and "items" in body:
        return body["items"]
    if isinstance(body, list):
        return body
    return []


def main() -> None:
    url = os.environ["DATABASE_URL"]
    if "protrack_app" not in url or "protrack_migrator" in url or "protrack_empty" in url:
        raise SystemExit("workflow refused: application URL is not protrack_app on the phase 4 database")
    _seed()
    from fastapi.testclient import TestClient

    from app.core.auth import decode_access_token
    from app.main import app

    result = {}
    with TestClient(app, raise_server_exceptions=False) as client:
        bad = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody-phase4@example.com", "password": "not-a-real-password"},
        )
        result["unknown_login"] = bad.status_code
        wrong = client.post(
            "/api/v1/auth/login",
            json={"email": "phase4-a@example.com", "password": "wrong-password"},
        )
        result["wrong_password"] = wrong.status_code
        inactive = client.post(
            "/api/v1/auth/login",
            json={"email": "phase4-inactive@example.com", "password": PASSWORD},
        )
        result["inactive"] = inactive.status_code
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "phase4-a@example.com", "password": PASSWORD},
        )
        result["login"] = login.status_code
        if login.status_code != 200:
            print(json.dumps(result))
            raise SystemExit(1)
        token = login.json()["access_token"]
        payload = decode_access_token(token)
        result["token_tenant"] = str(payload.tenant_id) == str(TENANT_A)
        headers = {"Authorization": f"Bearer {token}"}
        me = client.get("/api/v1/auth/me", headers=headers)
        result["me"] = me.status_code
        other = client.get(
            "/api/v1/auth/me",
            headers={**headers, "X-Tenant-Id": str(TENANT_B)},
        )
        result["cross_tenant_header"] = other.status_code
        suffix = uuid.uuid4().hex[:8]
        customer = client.post(
            "/api/v1/customers",
            headers=headers,
            json={"name": f"Phase4 Customer {suffix}", "code": suffix[:8].upper()},
        )
        result["customer"] = customer.status_code
        customer_id = customer.json().get("id") if customer.status_code == 201 else None
        contact_status = None
        if customer_id:
            contact = client.post(
                "/api/v1/contacts",
                headers=headers,
                json={
                    "customer_id": customer_id,
                    "first_name": "Pat",
                    "last_name": "Contact",
                    "email": f"pat-{suffix}@example.com",
                },
            )
            contact_status = contact.status_code
        result["contact"] = contact_status
        stream = client.post(
            "/api/v1/streams",
            headers=headers,
            json={"name": f"Phase4 Stream {suffix}"},
        )
        result["stream"] = stream.status_code
        stream_id = stream.json().get("id") if stream.status_code == 201 else None
        team = client.post(
            "/api/v1/teams",
            headers=headers,
            json={"name": f"Phase4 Team {suffix}"},
        )
        result["team"] = team.status_code
        team_id = team.json().get("id") if team.status_code == 201 else None
        project = client.post(
            "/api/v1/projects",
            headers=headers,
            json={
                "tool_number": f"P4-{suffix}",
                "part_description": "Phase 4 part",
                "customer_id": customer_id,
                "project_classification": "full_design",
                "stream_id": stream_id,
            },
        )
        result["project"] = project.status_code
        if project.status_code != 201:
            result["project_detail"] = project.json()
        project_id = project.json().get("id") if project.status_code == 201 else None
        week = date(2026, 1, 5) + timedelta(days=(uuid.uuid4().int % 400) * 7)
        timesheet = client.post(
            "/api/v1/timesheets",
            headers=headers,
            json={"user_id": me.json()["id"], "week_start": str(week)},
        )
        result["timesheet"] = timesheet.status_code
        centre_id = None
        from app.core.request_context import set_tenant_id
        from app.db.pg_rls import sync_session_rls
        from app.db.session import SessionLocal
        from app.models.finance import CostCentre, Currency

        centre_db = SessionLocal()
        try:
            set_tenant_id(TENANT_A)
            sync_session_rls(centre_db)
            if centre_db.get(Currency, "INR") is None:
                centre_db.add(
                    Currency(code="INR", name="Indian Rupee", symbol="Rs", is_active=True, is_base=True)
                )
            centre = CostCentre(code=f"P4{suffix[:6].upper()}", name=f"Phase4 Centre {suffix}")
            centre_db.add(centre)
            centre_db.commit()
            centre_id = str(centre.id)
        finally:
            centre_db.close()
        expense = client.post(
            "/api/v1/finance/expenses",
            headers=headers,
            json={
                "cost_centre_id": centre_id,
                "team_id": team_id,
                "name": "Phase4 expense",
                "amount": "10.50",
                "purchase_date": "2026-01-05",
                "project_id": project_id,
            },
        )
        result["expense"] = expense.status_code
        if expense.status_code != 201:
            try:
                result["expense_detail"] = expense.json()
            except Exception:
                result["expense_detail"] = {"status": expense.status_code}
        quote = client.post(
            "/api/v1/finance/quotes/manual",
            headers=headers,
            json={
                "team_id": team_id,
                "customer_id": customer_id,
                "tool_number": f"Q{suffix}",
                "quoted_revenue": "2500.00",
                "external_quote_number": f"QT-{suffix}",
                "currency_code": "INR",
            },
        )
        result["quote"] = quote.status_code
        quote_id = None
        if quote.status_code == 200:
            body = quote.json()
            quote_id = (body.get("quote_ids") or [None])[0]
        invoice = client.post(
            f"/api/v1/finance/quotes/{quote_id}/invoice-lines",
            headers=headers,
            json={"amount": "100.00", "line_date": "2026-01-06", "invoice_number": f"INV-{suffix}"},
        ) if quote_id else None
        result["invoice"] = None if invoice is None else invoice.status_code
        payment = client.post(
            f"/api/v1/finance/quotes/{quote_id}/payment-lines",
            headers=headers,
            json={"amount": "40.00", "line_date": "2026-01-07", "reference": f"PAY-{suffix}"},
        ) if quote_id else None
        result["payment"] = None if payment is None else payment.status_code
        asset_type = client.post(
            "/api/v1/it/asset-types",
            headers=headers,
            json={"code": suffix[:8], "name": f"Phase5 type {suffix}", "category": "other"},
        )
        result["asset_type"] = asset_type.status_code
        asset_type_id = asset_type.json().get("id") if asset_type.status_code == 201 else None
        asset = client.post(
            "/api/v1/it/assets",
            headers=headers,
            json={"asset_type_id": asset_type_id, "serial_number": f"SN-{suffix}"},
        ) if asset_type_id else None
        result["asset"] = None if asset is None else asset.status_code
        asset_id = asset.json().get("id") if asset is not None and asset.status_code == 201 else None
        course = client.post(
            "/api/v1/hr/training/courses",
            headers=headers,
            json={"code": suffix[:8], "title": f"Phase5 course {suffix}"},
        )
        result["hr_course"] = course.status_code
        ticket = client.post(
            "/api/v1/tickets",
            headers=headers,
            json={"title": f"Phase5 ticket {suffix}", "category": "it", "description": "Synthetic"},
        )
        result["ticket"] = ticket.status_code
        ticket_id = ticket.json().get("id") if ticket.status_code == 201 else None
        result["notifications"] = client.get("/api/v1/notifications", headers=headers).status_code
        login_b = client.post(
            "/api/v1/auth/login",
            json={"email": "phase4-b@example.com", "password": PASSWORD},
        )
        headers_b = {"Authorization": f"Bearer {login_b.json()['access_token']}"}
        listed = client.get("/api/v1/customers", headers=headers_b)
        names = [row.get("name") for row in _rows(listed.json())]
        result["tenant_b_sees_phase4_customer"] = any(
            isinstance(name, str) and name.startswith("Phase4 Customer") for name in names
        )
        result["tenant_b_customers"] = listed.status_code
        listed_quotes = client.get("/api/v1/finance/quotes", headers=headers_b)
        result["tenant_b_quotes"] = listed_quotes.status_code
        result["tenant_b_sees_quote"] = f"QT-{suffix}" in listed_quotes.text
        if quote_id:
            patched = client.patch(
                f"/api/v1/finance/quotes/{quote_id}",
                headers=headers_b,
                json={"payment_terms": "should-not-apply"},
            )
            result["tenant_b_patch_quote"] = patched.status_code
        assets = client.get("/api/v1/it/assets", headers=headers_b)
        result["tenant_b_assets"] = assets.status_code
        result["tenant_b_sees_asset"] = f"SN-{suffix}" in assets.text
        if asset_id:
            asset_patch = client.patch(
                f"/api/v1/it/assets/{asset_id}",
                headers=headers_b,
                json={"notes": "should-not-apply"},
            )
            result["tenant_b_patch_asset"] = asset_patch.status_code
        courses = client.get("/api/v1/hr/training/courses", headers=headers_b)
        result["tenant_b_courses"] = courses.status_code
        result["tenant_b_sees_course"] = f"Phase5 course {suffix}" in courses.text
        if ticket_id:
            foreign_ticket = client.get(f"/api/v1/tickets/{ticket_id}", headers=headers_b)
            result["tenant_b_ticket"] = foreign_ticket.status_code
            ticket_patch = client.patch(
                f"/api/v1/tickets/{ticket_id}",
                headers=headers_b,
                json={"title": "should-not-apply"},
            )
            result["tenant_b_patch_ticket"] = ticket_patch.status_code
    destination = os.environ.get("PHASE4_RESULT")
    if destination:
        with open(destination, "w", encoding="utf-8") as handle:
            json.dump(result, handle)
    print(json.dumps({key: value for key, value in result.items() if not key.endswith("_detail")}))


if __name__ == "__main__":
    main()
