"""Catalog check: every protected table hides rows from protrack_app without its tenant.

This only reads protrack_empty. It does not reset that database.
"""

from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine, text

URL = os.getenv("PROTRACK_APP_DATABASE_URL", "")

pytestmark = pytest.mark.skipif(not URL, reason="PROTRACK_APP_DATABASE_URL is not set")


def test_every_rls_table_hides_rows_from_other_and_missing_context():
    engine = create_engine(URL)
    with engine.connect() as connection:
        identity = connection.execute(
            text(
                "SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            )
        ).one()
        assert identity[0] == "protrack_app"
        assert identity[1] is False
        assert identity[2] is False
        tables = connection.execute(
            text(
                """
                SELECT c.relname
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public' AND c.relkind = 'r'
                  AND c.relrowsecurity AND c.relforcerowsecurity
                ORDER BY 1
                """
            )
        ).scalars().all()
        assert len(tables) >= 196
        assert "tenant_runtime_bind" in tables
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
        leaks = []
        for table in tables:
            nested = connection.begin_nested()
            try:
                connection.execute(text("SELECT public.protrack_clear_tenant_bind()"))
                visible = int(
                    connection.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar() or 0
                )
            except Exception as exc:
                nested.rollback()
                if "permission denied" not in str(exc).lower():
                    leaks.append(f"{table}: {type(exc).__name__}")
                continue
            nested.commit()
            if visible:
                leaks.append(f"{table}: visible with no tenant")
        connection.rollback()
    engine.dispose()
    assert leaks == []
