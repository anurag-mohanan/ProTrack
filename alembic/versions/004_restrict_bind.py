"""Stop the application role from choosing a tenant by UUID.

Revision ID: 004_restrict_bind
Revises: 003_tenant_bind
Create Date: 2026-11-27

``protrack_bind_tenant(uuid)`` stays available to the migration owner so
``protrack_bind_user`` and ``protrack_bind_job`` can call it. The application
role cannot execute it. Those two functions return void, so their result is
not a tenant id.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

from app.db.pg_rls import APP_ROLE, _role_name

revision: str = "004_restrict_bind"
down_revision: Union[str, None] = "003_tenant_bind"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        raise RuntimeError("004_restrict_bind applies to PostgreSQL only.")
    role = _role_name(APP_ROLE)
    op.execute(f"REVOKE ALL ON FUNCTION public.protrack_bind_tenant(uuid) FROM PUBLIC")
    op.execute(f"REVOKE ALL ON FUNCTION public.protrack_bind_tenant(uuid) FROM {role}")
    op.execute("DROP FUNCTION IF EXISTS public.protrack_bind_user(uuid)")
    op.execute("DROP FUNCTION IF EXISTS public.protrack_bind_job(uuid)")
    op.execute(
        """
        CREATE FUNCTION public.protrack_bind_user(p_user_id uuid)
        RETURNS void
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_tenant uuid;
        BEGIN
            SELECT tenant_id INTO v_tenant
            FROM users
            WHERE id = p_user_id
              AND is_active IS TRUE
              AND is_archived IS NOT TRUE
              AND is_deleted IS NOT TRUE;
            IF v_tenant IS NULL THEN
                RAISE EXCEPTION 'tenant context rejected' USING ERRCODE = '42501';
            END IF;
            PERFORM public.protrack_bind_tenant(v_tenant);
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION public.protrack_bind_job(p_job_id uuid)
        RETURNS void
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
            PERFORM public.protrack_bind_tenant(v_tenant);
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_next_queued_job_id()
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_id uuid;
        BEGIN
            SELECT id INTO v_id
            FROM background_jobs
            WHERE status = 'queued' AND run_after <= now()
            ORDER BY created_at
            LIMIT 1
            FOR UPDATE SKIP LOCKED;
            RETURN v_id;
        END;
        $$;
        """
    )
    for signature in (
        "protrack_bind_user(uuid)",
        "protrack_bind_job(uuid)",
        "protrack_next_queued_job_id()",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION public.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{signature} TO {role}")
        op.execute(f"ALTER FUNCTION public.{signature} OWNER TO protrack_migrator")
    op.execute("ALTER FUNCTION public.protrack_bind_tenant(uuid) OWNER TO protrack_migrator")


def downgrade() -> None:
    raise RuntimeError(
        "Downgrade of 004_restrict_bind was not executed. Restore a backup instead."
    )
