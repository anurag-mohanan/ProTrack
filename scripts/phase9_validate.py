"""Read checks and one synthetic login against protrack_phase9. No source writes."""

from __future__ import annotations

import json
import os
import sys
import uuid

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

APP = "postgresql+psycopg2://protrack_app:protrack_app_dev@127.0.0.1:54329/protrack_phase9"
PASSWORD = "Phase9Pass!"
EMAIL = "phase9-rehearsal@example.com"


def sql_checks() -> dict:
    engine = create_engine(APP)
    result: dict = {}
    with engine.connect() as connection:
        role = connection.execute(
            text(
                "SELECT current_user, current_database(), inet_server_port(), rolsuper, rolbypassrls "
                "FROM pg_roles WHERE rolname = current_user"
            )
        ).one()
        result["role"] = role[0]
        result["database"] = role[1]
        result["port"] = int(role[2])
        result["superuser"] = bool(role[3])
        result["bypass"] = bool(role[4])
        if role[0] != "protrack_app" or role[1] != "protrack_phase9" or role[3] or role[4]:
            raise SystemExit("refusing validation on an unexpected database")
        hidden = connection.execute(text("SELECT COUNT(*) FROM projects")).scalar()
        result["projects_without_bind"] = int(hidden or 0)
        connection.execute(
            text("SELECT set_config('app.current_tenant_id', :tid, true)"),
            {"tid": "00000000-0000-4000-8000-000000000001"},
        )
        result["projects_after_set_config"] = int(
            connection.execute(text("SELECT COUNT(*) FROM projects")).scalar() or 0
        )
        denied = False
        try:
            with connection.begin_nested():
                connection.execute(
                    text(
                        "INSERT INTO tenant_runtime_bind (backend_pid, tenant_id) "
                        "VALUES (pg_backend_pid(), '00000000-0000-4000-8000-000000000001')"
                    )
                )
        except SQLAlchemyError:
            denied = True
        result["direct_bind_insert_denied"] = denied
        tenant = connection.execute(text("SELECT id FROM tenants")).scalar()
        result["tenant"] = str(tenant)
        connection.execute(
            text("SELECT public.protrack_bind_tenant(CAST(:tid AS uuid))"),
            {"tid": tenant},
        )
        result["projects"] = int(connection.execute(text("SELECT COUNT(*) FROM projects")).scalar() or 0)
        result["customers"] = int(connection.execute(text("SELECT COUNT(*) FROM customers")).scalar() or 0)
        result["contacts"] = int(connection.execute(text("SELECT COUNT(*) FROM contacts")).scalar() or 0)
        result["milestones"] = int(connection.execute(text("SELECT COUNT(*) FROM milestones")).scalar() or 0)
        result["timesheets"] = int(connection.execute(text("SELECT COUNT(*) FROM timesheets")).scalar() or 0)
        result["timesheet_entries"] = int(
            connection.execute(text("SELECT COUNT(*) FROM timesheet_entries")).scalar() or 0
        )
        result["quotes"] = int(connection.execute(text("SELECT COUNT(*) FROM quotes")).scalar() or 0)
        result["invoice_lines"] = int(
            connection.execute(text("SELECT COUNT(*) FROM quote_invoice_lines")).scalar() or 0
        )
        result["payment_lines"] = int(
            connection.execute(text("SELECT COUNT(*) FROM quote_payment_lines")).scalar() or 0
        )
        result["expenses"] = int(connection.execute(text("SELECT COUNT(*) FROM expenses")).scalar() or 0)
        result["tickets"] = int(connection.execute(text("SELECT COUNT(*) FROM tickets")).scalar() or 0)
        result["courses"] = int(
            connection.execute(text("SELECT COUNT(*) FROM training_courses")).scalar() or 0
        )
        result["assets"] = int(connection.execute(text("SELECT COUNT(*) FROM assets")).scalar() or 0)
        result["documents"] = int(
            connection.execute(text("SELECT COUNT(*) FROM document_assets")).scalar() or 0
        )
        lookup = connection.execute(
            text("SELECT * FROM protrack_auth_lookup_email(:email)"),
            {"email": EMAIL},
        ).mappings().all()
        result["lookup_columns_before_user"] = [sorted(row.keys()) for row in lookup]
        other = uuid.uuid4()
        rejected = False
        try:
            with connection.begin_nested():
                connection.execute(
                    text("SELECT public.protrack_bind_tenant(CAST(:tid AS uuid))"),
                    {"tid": other},
                )
        except SQLAlchemyError as exc:
            rejected = "42501" in str(getattr(exc.orig, "pgcode", "")) or "42501" in str(exc)
        result["unknown_tenant_rejected"] = rejected
        connection.rollback()
    engine.dispose()
    return result


def seed_and_http() -> dict:
    os.environ["DATABASE_URL"] = APP
    os.environ["PROTRACK_ENV"] = "development"
    os.environ["PROTRACK_FX_LIVE"] = "0"
    from fastapi.testclient import TestClient

    from app.core.request_context import set_tenant_id
    from app.core.security import hash_password, verify_password
    from app.db.pg_rls import sync_session_rls
    from app.db.session import SessionLocal
    from app.main import app
    from app.models.models import LoginSession, Role, User

    db = SessionLocal()
    tenant = db.execute(text("SELECT id FROM tenants")).scalar()
    set_tenant_id(tenant)
    sync_session_rls(db)
    role = db.query(Role).filter(Role.name == "Admin").one_or_none()
    if role is None:
        role = db.query(Role).first()
    existing = db.query(User).filter(User.email == EMAIL).one_or_none()
    if existing is None:
        user = User(
            email=EMAIL,
            password_hash=hash_password(PASSWORD),
            first_name="Phase",
            last_name="Nine",
            role_id=role.id,
            is_active=True,
        )
        db.add(user)
        db.commit()
        user_id = user.id
        stored_hash = user.password_hash
    else:
        user_id = existing.id
        stored_hash = existing.password_hash
    db.close()
    http = {
        "hash_prefix": stored_hash[:4],
        "hash_length": len(stored_hash),
        "local_verify": verify_password(PASSWORD, stored_hash),
    }

    client = TestClient(app)
    login = client.post("/api/v1/auth/token", data={"username": EMAIL, "password": PASSWORD})
    token = login.json().get("access_token") if login.status_code == 200 else None
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    unknown = client.post(
        "/api/v1/auth/token",
        data={"username": EMAIL, "password": "wrong-password"},
    )
    paths = {
        "projects": "/api/v1/projects",
        "customers": "/api/v1/customers",
        "timesheets": "/api/v1/timesheets",
        "quotes": "/api/v1/finance/quotes",
        "expenses": "/api/v1/finance/expenses",
        "tickets": "/api/v1/tickets",
        "courses": "/hr/training/courses",
    }
    http.update({"login": login.status_code, "wrong_password": unknown.status_code})
    for name, path in paths.items():
        response = client.get(path, headers=headers)
        http[name] = response.status_code
        if response.status_code == 200:
            body = response.json()
            if isinstance(body, list):
                http[f"{name}_count"] = len(body)
            elif isinstance(body, dict):
                for key in ("items", "results", "data"):
                    if isinstance(body.get(key), list):
                        http[f"{name}_count"] = len(body[key])
                        break
    db = SessionLocal()
    set_tenant_id(tenant)
    sync_session_rls(db)
    db.query(LoginSession).filter(LoginSession.user_id == user_id).delete()
    row = db.get(User, user_id)
    if row is not None:
        db.delete(row)
        db.commit()
    db.close()
    return http


if __name__ == "__main__":
    if "--http" in sys.argv:
        print(json.dumps(seed_and_http()))
    else:
        print(json.dumps(sql_checks()))
