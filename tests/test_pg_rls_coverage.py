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
        tenant_ids = [
            str(value)
            for value in connection.execute(text("SELECT id FROM tenants")).scalars().all()
        ]
        assert tenant_ids
        leaks = []
        for table in tables:
            has_id = connection.execute(
                text(
                    """
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = :table AND column_name = 'id'
                    """
                ),
                {"table": table},
            ).scalar()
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
            if not has_id:
                continue
            seen: list[set[str]] = []
            for tenant_id in tenant_ids:
                connection.execute(
                    text("SELECT public.protrack_bind_tenant(CAST(:tenant AS uuid))"),
                    {"tenant": tenant_id},
                )
                rows = connection.execute(text(f'SELECT id::text FROM "{table}"')).scalars().all()
                seen.append(set(rows))
            for index, left in enumerate(seen):
                for right in seen[index + 1 :]:
                    shared = left & right
                    if shared:
                        leaks.append(f"{table}: {len(shared)} ids visible to two tenants")
                        break
        connection.rollback()
    engine.dispose()
    assert leaks == []
