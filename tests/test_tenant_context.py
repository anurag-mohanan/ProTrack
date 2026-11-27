"""Tenant context is explicit: the signed-in user, never a header or a silent default."""

import uuid

from sqlalchemy import select

from app.core.auth import create_access_token, decode_access_token
from app.core.request_context import get_tenant_id, set_tenant_id
from app.db.tenant_filter import (
    MissingTenantContext,
    isolated_request_tenant,
    resolve_effective_tenant_id,
    without_tenant_filter,
)
from app.models.commercial import PROSOHM_TENANT_ID, Tenant
from app.models.models import Customer
from app.services.job_queue import enqueue_job, process_one
from tests.conftest import list_items


def test_missing_tenant_context_raises():
    set_tenant_id(None)
    try:
        resolve_effective_tenant_id()
        assert False, "missing context must not resolve"
    except MissingTenantContext:
        pass
    finally:
        set_tenant_id(PROSOHM_TENANT_ID)


def test_prosohm_login_and_me(client):
    me = client.get("/api/v1/auth/me", headers=client.auth_headers)
    assert me.status_code == 200, me.text
    assert me.json()["email"] == "admin@prosohm.com"


def test_prosohm_user_reads_own_customers(client, session):
    set_tenant_id(PROSOHM_TENANT_ID)
    own = session.scalar(select(Customer).limit(1))
    assert own is not None
    listed = client.get("/api/v1/customers?limit=100", headers=client.auth_headers)
    assert listed.status_code == 200, listed.text
    ids = {row["id"] for row in list_items(listed)}
    assert str(own.id) in ids


def test_header_cannot_select_another_tenant(client):
    headers = {**client.auth_headers, "X-Tenant-Id": str(uuid.uuid4())}
    denied = client.get("/api/v1/auth/me", headers=headers)
    assert denied.status_code == 403
    assert get_tenant_id() == PROSOHM_TENANT_ID


def test_invalid_tenant_header_is_rejected(client):
    headers = {**client.auth_headers, "X-Tenant-Id": "not-a-uuid"}
    rejected = client.get("/api/v1/auth/me", headers=headers)
    assert rejected.status_code == 400
    assert get_tenant_id() == PROSOHM_TENANT_ID


def test_mismatched_token_tenant_is_rejected(client):
    current = decode_access_token(client.auth_headers["Authorization"].split(" ", 1)[1])
    forged = create_access_token(
        user_id=current.sub,
        email=current.email,
        name=current.name or "Admin",
        role=current.role or "Admin",
        permissions=list(current.permissions),
        token_version=current.token_version,
        tenant_id=uuid.uuid4(),
    )
    denied = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert denied.status_code == 401


def test_legacy_token_without_tenant_claim_still_works(client):
    current = decode_access_token(client.auth_headers["Authorization"].split(" ", 1)[1])
    legacy = create_access_token(
        user_id=current.sub,
        email=current.email,
        name=current.name or "Admin",
        role=current.role or "Admin",
        permissions=list(current.permissions),
        token_version=current.token_version,
    )
    assert decode_access_token(legacy).tenant_id is None
    allowed = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {legacy}"})
    assert allowed.status_code == 200, allowed.text


def test_other_tenant_customer_is_not_visible(client, session):
    other_id = uuid.uuid4()
    with without_tenant_filter():
        session.add(
            Tenant(
                id=other_id,
                slug=f"hidden-{other_id.hex[:8]}",
                name="Hidden Tenant",
                edition="trial",
                is_active=True,
            )
        )
        session.flush()
        hidden = Customer(
            name="Hidden Tenant Customer",
            code=f"H{other_id.hex[:6]}",
            tenant_id=other_id,
            is_active=True,
        )
        session.add(hidden)
        session.commit()
        hidden_id = str(hidden.id)

    listed = client.get("/api/v1/customers?limit=200", headers=client.auth_headers)
    assert listed.status_code == 200, listed.text
    assert hidden_id not in {row["id"] for row in list_items(listed)}


def test_request_context_is_restored_after_success_and_failure(client):
    set_tenant_id(PROSOHM_TENANT_ID)
    ok = client.get("/api/v1/auth/me", headers=client.auth_headers)
    assert ok.status_code == 200
    assert get_tenant_id() == PROSOHM_TENANT_ID

    denied = client.get(
        "/api/v1/auth/me",
        headers={**client.auth_headers, "X-Tenant-Id": str(uuid.uuid4())},
    )
    assert denied.status_code == 403
    assert get_tenant_id() == PROSOHM_TENANT_ID


def test_isolated_request_restores_context_after_exception():
    set_tenant_id(PROSOHM_TENANT_ID)
    other = uuid.uuid4()
    try:
        with isolated_request_tenant():
            set_tenant_id(other)
            raise RuntimeError("request failed")
    except RuntimeError:
        pass
    assert get_tenant_id() == PROSOHM_TENANT_ID


def test_background_job_uses_its_tenant_and_restores_caller(session, monkeypatch):
    observed: dict[str, object] = {}

    def _record(_db, row):
        observed["during"] = get_tenant_id()
        observed["job_tenant"] = row.tenant_id

    monkeypatch.setattr("app.services.job_queue._execute", _record)
    set_tenant_id(PROSOHM_TENANT_ID)
    enqueue_job(session, job_type="prediction_run", commit=True)

    stale = uuid.uuid4()
    set_tenant_id(stale)
    processed = process_one(session)
    assert processed is not None
    assert observed["during"] == PROSOHM_TENANT_ID
    assert observed["job_tenant"] == PROSOHM_TENANT_ID
    assert get_tenant_id() == stale


def test_background_job_failure_does_not_keep_job_tenant(session, monkeypatch):
    def _boom(_db, _row):
        raise RuntimeError("job exploded")

    monkeypatch.setattr("app.services.job_queue._execute", _boom)
    set_tenant_id(PROSOHM_TENANT_ID)
    enqueue_job(session, job_type="prediction_run", commit=True)
    stale = uuid.uuid4()
    set_tenant_id(stale)
    processed = process_one(session)
    assert processed is not None
    assert processed.status in {"queued", "failed"}
    assert get_tenant_id() == stale
