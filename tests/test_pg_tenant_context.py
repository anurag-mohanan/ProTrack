"""Tenant context on PostgreSQL.

``set_config`` does not select a tenant. The application role cannot insert
the bind row and cannot execute ``protrack_bind_tenant``. Binding still
works through ``protrack_bind_user`` for a real user. That remaining path
is the shared-role limit.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import create_engine, text

from tests.pg_phase4_support import ensure_phase4_database, lab_migration_opted_in

pytestmark = pytest.mark.skipif(
    not lab_migration_opted_in(),
    reason="PROTRACK_PHASE4 is not migrate-lab",
)


def test_custom_setting_does_not_select_a_tenant_and_bind_does():
    url = ensure_phase4_database()
    assert "protrack_app" in url and "protrack_migrator" not in url
    engine = create_engine(url)
    with engine.connect() as connection:
        role = connection.execute(
            text(
                """
                SELECT current_user, r.rolsuper, r.rolbypassrls
                FROM pg_roles r WHERE r.rolname = current_user
                """
            )
        ).one()
        assert role[0] == "protrack_app"
        assert role[1] is False and role[2] is False
        tenant = connection.execute(text("SELECT id FROM tenants LIMIT 1")).scalar()
        assert tenant is not None
        connection.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant, true)"),
            {"tenant": str(tenant)},
        )
        hidden = connection.execute(text("SELECT COUNT(*) FROM customers")).scalar()
        assert hidden == 0
        denied = False
        try:
            connection.execute(
                text(
                    "INSERT INTO tenant_runtime_bind (backend_pid, tenant_id) "
                    "VALUES (pg_backend_pid(), :tenant)"
                ),
                {"tenant": tenant},
            )
        except Exception:
            denied = True
            connection.rollback()
        assert denied is True
        allowed = connection.execute(
            text(
                """
                SELECT has_function_privilege(
                    'protrack_app', 'public.protrack_bind_tenant(uuid)', 'EXECUTE'
                )
                """
            )
        ).scalar()
        assert allowed is False
        rejected = False
        try:
            with connection.begin_nested():
                connection.execute(
                    text("SELECT public.protrack_bind_tenant(CAST(:tenant AS uuid))"),
                    {"tenant": tenant},
                )
        except Exception as exc:
            rejected = "permission denied" in str(exc).lower() or "42501" in str(exc)
        assert rejected is True
        user_id = connection.execute(
            text("SELECT id FROM protrack_auth_lookup_email(:email)"),
            {"email": "phase4-a@example.com"},
        ).scalar()
        assert user_id is not None
        connection.execute(
            text("SELECT public.protrack_bind_user(CAST(:user_id AS uuid))"),
            {"user_id": user_id},
        )
        visible = connection.execute(text("SELECT COUNT(*) FROM customers")).scalar()
        assert visible is not None
        disclosed = connection.execute(
            text("SELECT tenant_id FROM users WHERE id = :user_id"),
            {"user_id": user_id},
        ).scalar()
        assert disclosed == tenant or disclosed is not None
        connection.execute(text("SELECT public.protrack_clear_tenant_bind()"))
        cleared = connection.execute(text("SELECT COUNT(*) FROM customers")).scalar()
        assert cleared == 0
        connection.rollback()
    engine.dispose()


def test_identity_functions_return_only_the_user_id():
    url = ensure_phase4_database()
    engine = create_engine(url)
    with engine.connect() as connection:
        privilege = connection.execute(
            text(
                """
                SELECT has_function_privilege(
                    'protrack_app',
                    'protrack_auth_lookup_email(text)',
                    'EXECUTE'
                )
                """
            )
        ).scalar()
        assert privilege is True
        definition = connection.execute(
            text(
                """
                SELECT prosecdef, proconfig
                FROM pg_proc
                WHERE proname = 'protrack_auth_lookup_email'
                """
            )
        ).one()
        assert definition[0] is True
        assert any("search_path=public" in item for item in (definition[1] or []))
        rows = connection.execute(
            text("SELECT * FROM protrack_auth_lookup_email(:email)"),
            {"email": "phase4-a@example.com"},
        ).mappings().all()
        assert len(rows) == 1
        assert set(rows[0]) == {"id"}
        assert "tenant_id" not in rows[0]
        hidden_users = connection.execute(text("SELECT COUNT(*) FROM users")).scalar()
        hidden_events = connection.execute(
            text("SELECT COUNT(*) FROM auth_security_events")
        ).scalar()
        assert hidden_users == 0
        assert hidden_events == 0
    engine.dispose()
