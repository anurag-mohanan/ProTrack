"""Tenant context boundary on PostgreSQL.

``protrack_app`` is allowed to set ``app.current_tenant_id``. The policies stop
queries that run without a tenant. They do not stop this role from choosing a
tenant. The HTTP API must ignore a client tenant header that does not match
the authenticated user.
"""

from __future__ import annotations

import os
import uuid

import pytest
from sqlalchemy import create_engine, text

from tests.pg_phase4_support import ensure_phase4_database

pytestmark = pytest.mark.skipif(
    not os.getenv("PROTRACK_PHASE4"),
    reason="PROTRACK_PHASE4 is not set",
)


def test_runtime_role_can_set_the_tenant_setting_and_a_rollback_clears_it():
    url = ensure_phase4_database()
    assert "protrack_app" in url and "protrack_migrator" not in url
    engine = create_engine(url)
    marker = uuid.uuid4()
    with engine.connect() as first:
        transaction = first.begin()
        role = first.execute(
            text(
                """
                SELECT current_user, r.rolsuper, r.rolbypassrls
                FROM pg_roles r WHERE r.rolname = current_user
                """
            )
        ).one()
        assert role[0] == "protrack_app"
        assert role[1] is False and role[2] is False
        first.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant, true)"),
            {"tenant": str(marker)},
        )
        seen = first.execute(
            text("SELECT current_setting('app.current_tenant_id', true)")
        ).scalar()
        assert seen == str(marker)
        transaction.rollback()
        cleared = first.execute(
            text("SELECT current_setting('app.current_tenant_id', true)")
        ).scalar()
        assert cleared in {None, ""}
    with engine.connect() as second:
        reused = second.execute(
            text("SELECT current_setting('app.current_tenant_id', true)")
        ).scalar()
        assert reused in {None, ""}
    engine.dispose()


def test_identity_functions_return_only_id_and_tenant_and_users_stay_hidden():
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
        assert set(rows[0]) == {"id", "tenant_id"}
        assert str(rows[0]["tenant_id"]) == "11111111-1111-4111-8111-111111111111"
        hidden_users = connection.execute(text("SELECT COUNT(*) FROM users")).scalar()
        hidden_events = connection.execute(
            text("SELECT COUNT(*) FROM auth_security_events")
        ).scalar()
        assert hidden_users == 0
        assert hidden_events == 0
    engine.dispose()
