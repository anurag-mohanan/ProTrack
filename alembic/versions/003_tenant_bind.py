"""Bind tenant context in a table the application role cannot write.

Revision ID: 003_tenant_bind
Revises: 002_auth_lookup
Create Date: 2026-11-27

Policies call ``protrack_active_tenant()`` instead of ``current_setting``.
``set_config('app.current_tenant_id', ...)`` no longer selects a tenant.
Identity lookups return only ``id``.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

from app.db.pg_rls import APP_ROLE, _role_name, apply_rls_policies

revision: str = "003_tenant_bind"
down_revision: Union[str, None] = "002_auth_lookup"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        raise RuntimeError("003_tenant_bind applies to PostgreSQL only.")
    role = _role_name(APP_ROLE)
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS tenant_runtime_bind (
            backend_pid integer PRIMARY KEY,
            tenant_id uuid NOT NULL,
            bound_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute("ALTER TABLE tenant_runtime_bind ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE tenant_runtime_bind FORCE ROW LEVEL SECURITY")
    op.execute(f"REVOKE ALL ON TABLE tenant_runtime_bind FROM PUBLIC")
    op.execute(f"REVOKE ALL ON TABLE tenant_runtime_bind FROM {role}")
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_active_tenant()
        RETURNS uuid
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT tenant_id
            FROM tenant_runtime_bind
            WHERE backend_pid = pg_backend_pid()
        $$;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_clear_tenant_bind()
        RETURNS void
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            DELETE FROM tenant_runtime_bind WHERE backend_pid = pg_backend_pid()
        $$;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_bind_tenant(p_tenant uuid)
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            IF p_tenant IS NULL THEN
                DELETE FROM tenant_runtime_bind WHERE backend_pid = pg_backend_pid();
                RETURN NULL;
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM tenants WHERE id = p_tenant AND is_active IS TRUE
            ) THEN
                RAISE EXCEPTION 'tenant context rejected' USING ERRCODE = '42501';
            END IF;
            INSERT INTO tenant_runtime_bind (backend_pid, tenant_id)
            VALUES (pg_backend_pid(), p_tenant)
            ON CONFLICT (backend_pid) DO UPDATE
                SET tenant_id = EXCLUDED.tenant_id,
                    bound_at = now();
            RETURN p_tenant;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_bind_user(p_user_id uuid)
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_tenant uuid;
        BEGIN
            SELECT tenant_id INTO v_tenant FROM users WHERE id = p_user_id;
            IF v_tenant IS NULL THEN
                RAISE EXCEPTION 'tenant context rejected' USING ERRCODE = '42501';
            END IF;
            RETURN public.protrack_bind_tenant(v_tenant);
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_bind_job(p_job_id uuid)
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_tenant uuid;
        BEGIN
            SELECT tenant_id INTO v_tenant FROM background_jobs WHERE id = p_job_id;
            IF v_tenant IS NULL THEN
                RAISE EXCEPTION 'tenant context rejected' USING ERRCODE = '42501';
            END IF;
            RETURN public.protrack_bind_tenant(v_tenant);
        END;
        $$;
        """
    )
    for name, argument in (
        ("protrack_auth_lookup_email", "text"),
        ("protrack_auth_lookup_id", "uuid"),
        ("protrack_auth_lookup_subject", "text"),
    ):
        op.execute(f"DROP FUNCTION IF EXISTS public.{name}({argument})")
    op.execute(
        """
        CREATE FUNCTION public.protrack_auth_lookup_email(p_email text)
        RETURNS TABLE (id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT u.id
            FROM users u
            WHERE lower(u.email) = lower(btrim(p_email))
            LIMIT 2
        $$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.protrack_auth_lookup_id(p_user_id uuid)
        RETURNS TABLE (id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT u.id FROM users u WHERE u.id = p_user_id LIMIT 2
        $$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.protrack_auth_lookup_subject(p_subject text)
        RETURNS TABLE (id uuid)
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT u.id FROM users u WHERE u.sso_subject = p_subject LIMIT 2
        $$;
        """
    )
    names = (
        ("protrack_active_tenant", ""),
        ("protrack_clear_tenant_bind", ""),
        ("protrack_bind_tenant", "uuid"),
        ("protrack_bind_user", "uuid"),
        ("protrack_bind_job", "uuid"),
        ("protrack_auth_lookup_email", "text"),
        ("protrack_auth_lookup_id", "uuid"),
        ("protrack_auth_lookup_subject", "text"),
    )
    for name, argument in names:
        signature = f"{name}({argument})"
        op.execute(f"REVOKE ALL ON FUNCTION public.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{signature} TO {role}")
        op.execute(f"ALTER FUNCTION public.{signature} OWNER TO protrack_migrator")
    apply_rls_policies(bind)


def downgrade() -> None:
    raise RuntimeError(
        "Downgrade of 003_tenant_bind was not executed. Restore a backup instead."
    )
