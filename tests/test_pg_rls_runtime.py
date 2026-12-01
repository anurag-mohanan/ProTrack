"""RLS enforcement against an isolated PostgreSQL database as protrack_app.

Skipped unless PROTRACK_APP_DATABASE_URL is set. The URL must be the runtime
role on an empty migrated database, never the Prosohm SQLite file and never
the migration or bootstrap superuser.
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid

import pytest
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.orm import selectinload, sessionmaker

from app.core.request_context import set_tenant_id, set_user_id
from tests.pg_membership import seed_member
from app.db.import_models import import_all_models
from app.db.pg_rls import register_pg_rls_session_hooks

from tests.pg_phase4_support import assert_lab_target, lab_migration_opted_in


def _runtime_lab_enabled() -> bool:
    url = os.getenv("PROTRACK_APP_DATABASE_URL", "").strip()
    if not url or not lab_migration_opted_in():
        return False
    try:
        assert_lab_target(url, allowed_databases=frozenset({"protrack_phase4", "protrack_test"}))
    except RuntimeError:
        return False
    return True


pytestmark = pytest.mark.skipif(
    not _runtime_lab_enabled(),
    reason="PROTRACK_PHASE4=migrate-lab and a loopback lab URL are required",
)

APP_URL = os.getenv("PROTRACK_APP_DATABASE_URL", "")
_MEMBERS: dict[uuid.UUID, uuid.UUID] = {}


def _migrator_url() -> str:
    return APP_URL.replace(
        "protrack_app:protrack_app_dev",
        "protrack_migrator:protrack_migrator_dev",
    )


def _bind(tenant_id: uuid.UUID) -> None:
    if tenant_id not in _MEMBERS:
        _MEMBERS[tenant_id] = seed_member(
            _migrator_url(),
            tenant_id,
            f"phase10-{tenant_id.hex[:12]}@example.com",
        )
    set_user_id(_MEMBERS[tenant_id])
    set_tenant_id(tenant_id)


def _clear() -> None:
    set_user_id(None)
    set_tenant_id(None)


@pytest.fixture(scope="module")
def engine():
    register_pg_rls_session_hooks()
    import_all_models()
    eng = create_engine(APP_URL, pool_size=1, max_overflow=0, pool_pre_ping=True)
    yield eng
    eng.dispose()


@pytest.fixture
def db_factory(engine):
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def _open():
        return factory()

    return _open


def _identity(connection) -> dict:
    row = connection.execute(
        text(
            """
            SELECT current_user AS user_name,
                   inet_server_addr()::text AS host,
                   inet_server_port() AS port,
                   current_database() AS db_name,
                   r.rolsuper,
                   r.rolbypassrls,
                   r.rolcreatedb,
                   r.rolcreaterole
            FROM pg_roles r
            WHERE r.rolname = current_user
            """
        )
    ).mappings().one()
    return dict(row)


def test_runtime_role_is_restricted(engine):
    with engine.connect() as connection:
        identity = _identity(connection)
        owner = connection.execute(
            text("SELECT tableowner FROM pg_tables WHERE tablename = 'projects'")
        ).scalar()
        can_create = connection.execute(
            text("SELECT has_schema_privilege(current_user, 'public', 'CREATE')")
        ).scalar()
        can_insert = connection.execute(
            text("SELECT has_table_privilege(current_user, 'projects', 'INSERT')")
        ).scalar()
    assert identity["db_name"] == "protrack_empty"
    assert identity["port"] == 54329
    assert identity["host"].startswith("127.0.0.1")
    assert identity["user_name"] == "protrack_app"
    assert identity["rolsuper"] is False
    assert identity["rolbypassrls"] is False
    assert identity["rolcreatedb"] is False
    assert owner == "protrack_migrator"
    assert owner != identity["user_name"]
    assert can_create is False
    assert can_insert is True


def test_schema_revision_rls_and_exemptions(engine):
    with engine.connect() as connection:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
        tables = connection.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
            )
        ).scalar()
        forced = connection.execute(
            text(
                """
                SELECT COUNT(*) FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relkind = 'r'
                  AND c.relrowsecurity AND c.relforcerowsecurity
                """
            )
        ).scalar()
        policies = connection.execute(
            text(
                "SELECT COUNT(*) FROM pg_policies WHERE policyname = 'protrack_tenant_isolation'"
            )
        ).scalar()
        exempt = connection.execute(
            text(
                """
                SELECT c.relname FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relkind = 'r' AND NOT c.relrowsecurity
                ORDER BY 1
                """
            )
        ).scalars().all()
        fk_count = connection.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.table_constraints "
                "WHERE constraint_schema = 'public' AND constraint_type = 'FOREIGN KEY'"
            )
        ).scalar()
        index_count = connection.execute(
            text("SELECT COUNT(*) FROM pg_indexes WHERE schemaname = 'public'")
        ).scalar()
    from app.db.schema_guard import ALEMBIC_HEAD

    assert revision == ALEMBIC_HEAD
    assert tables >= 197
    assert forced >= 197
    assert policies == 195
    assert {"alembic_version", "currencies", "tenants"} <= set(exempt)
    assert "auth_security_events" not in set(exempt)
    assert fk_count > 0
    assert index_count > 0


def test_select_insert_update_delete_raw_sql_and_relationships(engine, db_factory):
    from app.models.models import Contact, Customer

    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tenants (id, slug, name, edition, is_active) "
                "VALUES (:id, :slug, :name, 'trial', true)"
            ),
            [
                {"id": tenant_a, "slug": f"a-{tenant_a.hex[:8]}", "name": "Tenant A"},
                {"id": tenant_b, "slug": f"b-{tenant_b.hex[:8]}", "name": "Tenant B"},
            ],
        )

    def add_customer(tenant_id: uuid.UUID, name: str, code: str) -> tuple[uuid.UUID, uuid.UUID]:
        _bind(tenant_id)
        db = db_factory()
        try:
            customer = Customer(name=name, code=code, is_active=True)
            db.add(customer)
            db.flush()
            contact = Contact(
                customer_id=customer.id,
                first_name=name,
                last_name="Contact",
                is_primary=True,
                is_active=True,
            )
            db.add(contact)
            db.commit()
            return customer.id, contact.id
        finally:
            db.close()

    customer_a, contact_a = add_customer(tenant_a, "Alpha Customer", f"A{tenant_a.hex[:6]}")
    customer_b, contact_b = add_customer(tenant_b, "Beta Customer", f"B{tenant_b.hex[:6]}")

    _bind(tenant_a)
    db = db_factory()
    try:
        visible = set(db.scalars(select(Customer.id)).all())
        assert customer_a in visible
        assert customer_b not in visible
        loaded = db.scalar(
            select(Customer).options(selectinload(Customer.contacts)).where(Customer.id == customer_a)
        )
        assert loaded is not None
        assert [row.id for row in loaded.contacts] == [contact_a]
        lazy = db.get(Customer, customer_a)
        assert lazy is not None
        assert [row.id for row in lazy.contacts] == [contact_a]
        assert db.get(Contact, contact_b) is None
        raw_other = db.execute(
            text("SELECT id FROM customers WHERE id = :id"),
            {"id": customer_b},
        ).first()
        assert raw_other is None
        raw_own = db.execute(
            text("SELECT id FROM customers WHERE id = :id"),
            {"id": customer_a},
        ).first()
        assert raw_own is not None
    finally:
        db.close()

    _bind(tenant_b)
    db = db_factory()
    try:
        visible = set(db.scalars(select(Customer.id)).all())
        assert customer_b in visible
        assert customer_a not in visible
        assert db.get(Contact, contact_a) is None
    finally:
        db.close()

    _clear()
    db = db_factory()
    try:
        from app.db.tenant_filter import MissingTenantContext

        with pytest.raises(MissingTenantContext):
            db.scalars(select(Customer.id)).all()
    finally:
        db.close()

    with engine.connect() as raw:
        raw.execute(text("SELECT public.protrack_clear_tenant_bind()"))
        assert raw.execute(text("SELECT id FROM customers")).all() == []
        assert raw.execute(text("SELECT id FROM contacts")).all() == []
        raw.execute(text("SELECT set_config('app.current_tenant_id', 'not-a-uuid', true)"))
        assert raw.execute(text("SELECT id FROM customers")).all() == []
        raw.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant, true)"),
            {"tenant": str(tenant_a)},
        )
        assert raw.execute(text("SELECT id FROM customers")).all() == []
        raw.rollback()

    _bind(tenant_a)
    db = db_factory()
    try:
        smuggled = Customer(name="Smuggled", code=f"S{tenant_b.hex[:6]}", tenant_id=tenant_b)
        db.add(smuggled)
        with pytest.raises(Exception):
            db.commit()
        db.rollback()
    finally:
        db.close()

    _clear()
    db = db_factory()
    try:
        db.add(Customer(name="No tenant", code=f"N{tenant_a.hex[:6]}", tenant_id=tenant_a))
        with pytest.raises(Exception):
            db.commit()
        db.rollback()
    finally:
        db.close()

    _bind(tenant_a)
    db = db_factory()
    try:
        moved = db.get(Customer, customer_a)
        assert moved is not None
        moved.tenant_id = tenant_b
        with pytest.raises(Exception):
            db.commit()
        db.rollback()
        other = db.execute(
            text("UPDATE customers SET name = 'hacked' WHERE id = :id"),
            {"id": customer_b},
        )
        assert other.rowcount == 0
        own = db.execute(
            text("UPDATE customers SET name = 'Alpha renamed' WHERE id = :id"),
            {"id": customer_a},
        )
        assert own.rowcount == 1
        removed = db.execute(delete(Customer).where(Customer.id == customer_b))
        assert removed.rowcount == 0
        db.commit()
    finally:
        db.close()

    _bind(tenant_a)
    db = db_factory()
    try:
        gone = db.execute(delete(Contact).where(Contact.id == contact_a))
        assert gone.rowcount == 1
        still_there = db.execute(delete(Contact).where(Contact.id == contact_b))
        assert still_there.rowcount == 0
        db.commit()
    finally:
        db.close()

    _clear()
    db = db_factory()
    try:
        blocked = db.execute(text("DELETE FROM customers WHERE id = :id"), {"id": customer_b})
        assert blocked.rowcount == 0
        db.commit()
    finally:
        db.close()


def test_pooled_connection_does_not_keep_tenant(engine, db_factory):
    from app.models.models import Customer

    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tenants (id, slug, name, edition, is_active) "
                "VALUES (:id, :slug, :name, 'trial', true)"
            ),
            [
                {"id": tenant_a, "slug": f"pool-a-{tenant_a.hex[:8]}", "name": "Pool A"},
                {"id": tenant_b, "slug": f"pool-b-{tenant_b.hex[:8]}", "name": "Pool B"},
            ],
        )

    def insert(tenant_id: uuid.UUID, name: str) -> uuid.UUID:
        _bind(tenant_id)
        db = db_factory()
        try:
            row = Customer(name=name, code=f"P{tenant_id.hex[:6]}", is_active=True)
            db.add(row)
            db.commit()
            return row.id
        finally:
            db.close()

    customer_a = insert(tenant_a, "Pool Alpha")
    customer_b = insert(tenant_b, "Pool Beta")

    _bind(tenant_a)
    first = db_factory()
    try:
        pid_a = first.execute(text("SELECT pg_backend_pid()")).scalar()
        assert first.get(Customer, customer_a) is not None
        assert first.get(Customer, customer_b) is None
        first.commit()
    finally:
        first.close()

    _bind(tenant_b)
    second = db_factory()
    try:
        pid_b = second.execute(text("SELECT pg_backend_pid()")).scalar()
        assert pid_b == pid_a
        assert second.get(Customer, customer_b) is not None
        assert second.get(Customer, customer_a) is None
        second.execute(text("SELECT 1/0"))
        second.commit()
        raise AssertionError("division should fail")
    except Exception as exc:
        if "division" not in str(exc).lower() and "division by zero" not in str(exc).lower():
            if "1/0" not in str(exc) and "division" not in repr(exc).lower():
                second.rollback()
                second.close()
                raise
        second.rollback()
    finally:
        if second.is_active:
            second.close()
        else:
            second.close()

    _clear()
    third = db_factory()
    try:
        pid_c = third.execute(text("SELECT pg_backend_pid()")).scalar()
        assert pid_c == pid_a
        assert third.execute(text("SELECT id FROM customers")).all() == []
        third.rollback()
    finally:
        third.close()


def test_background_job_uses_job_tenant(engine, db_factory, monkeypatch):
    from app.core.request_context import get_tenant_id
    from app.models.models import BackgroundJob
    from app.services.job_queue import enqueue_job, process_one

    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tenants (id, slug, name, edition, is_active) "
                "VALUES (:id, :slug, :name, 'trial', true)"
            ),
            [
                {"id": tenant_a, "slug": f"job-a-{tenant_a.hex[:8]}", "name": "Job A"},
                {"id": tenant_b, "slug": f"job-b-{tenant_b.hex[:8]}", "name": "Job B"},
            ],
        )
    seen: dict[str, object] = {}

    def _record(_db, row: BackgroundJob):
        seen["tenant"] = get_tenant_id()
        seen["job_tenant"] = row.tenant_id
        raise RuntimeError("stop after tenant check")

    monkeypatch.setattr("app.services.job_queue._execute", _record)
    _bind(tenant_a)
    db = db_factory()
    try:
        job = enqueue_job(db, job_type="prediction_run", commit=True)
        _bind(tenant_b)
        processed = None
        for _ in range(30):
            processed = process_one(db)
            if processed is None or processed.id == job.id:
                break
        assert processed is not None
        assert processed.id == job.id
        assert seen["tenant"] == tenant_a
        assert seen["job_tenant"] == tenant_a
        assert get_tenant_id() == tenant_b
    finally:
        db.close()


def test_application_startup_does_not_change_schema():
    app_url = os.environ["PROTRACK_APP_DATABASE_URL"]
    engine = create_engine(app_url)
    with engine.connect() as connection:
        before_tables = connection.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema='public' AND table_type='BASE TABLE'"
            )
        ).scalar()
        before_revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    engine.dispose()

    env = os.environ.copy()
    env["DATABASE_URL"] = app_url
    env["PROTRACK_ENV"] = "development"
    env["PROTRACK_FX_LIVE"] = "0"
    env.pop("PROTRACK_ENABLE_DEMO_SEED", None)
    code = (
        "from fastapi.testclient import TestClient\n"
        "from app.main import app\n"
        "with TestClient(app) as client:\n"
        "    response = client.get('/openapi.json')\n"
        "    assert response.status_code == 200, response.text\n"
        "    login = client.post('/api/v1/auth/login', json={'email':'nobody@example.com','password':'nope'})\n"
        "    assert login.status_code in {401, 400, 422}, login.status_code\n"
        "print('STARTUP_OK')\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=os.getcwd(),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )

    engine = create_engine(app_url)
    with engine.connect() as connection:
        after_tables = connection.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema='public' AND table_type='BASE TABLE'"
            )
        ).scalar()
        after_revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
        user = connection.execute(text("SELECT current_user")).scalar()
    engine.dispose()
    from app.db.schema_guard import ALEMBIC_HEAD

    assert after_tables == before_tables
    assert after_revision == before_revision
    assert user == "protrack_app"
    if before_revision == ALEMBIC_HEAD:
        assert completed.returncode == 0, completed.stdout + "\n" + completed.stderr
        assert "STARTUP_OK" in completed.stdout
    else:
        assert completed.returncode != 0
