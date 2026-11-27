"""Pre-tenant identity lookup and unattributed authentication events.

Revision ID: 002_auth_lookup
Revises: 001_r1_baseline
Create Date: 2026-11-26

The functions are owned by the migration role, which has BYPASSRLS, and are
executable only by ``protrack_app``. They return identity keys, not business
rows. ``auth_security_events`` has no tenant column. The application role can
insert a fixed set of reason codes and cannot select the rows.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

from app.db.pg_rls import APP_ROLE, _role_name

revision: str = "002_auth_lookup"
down_revision: Union[str, None] = "001_r1_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _function_sql(name: str, argument: str, predicate: str) -> str:
    return f"""
CREATE OR REPLACE FUNCTION public.{name}({argument})
RETURNS TABLE (id uuid, tenant_id uuid)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT u.id, u.tenant_id
    FROM users u
    WHERE {predicate}
    LIMIT 2
$$;
"""


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        raise RuntimeError("002_auth_lookup applies to PostgreSQL only.")
    role = _role_name(APP_ROLE)
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS auth_security_events (
            id uuid PRIMARY KEY,
            occurred_at timestamptz NOT NULL DEFAULT now(),
            reason_code text NOT NULL,
            email_fingerprint text NOT NULL,
            ip_address varchar(45),
            user_agent varchar(255)
        )
        """
    )
    op.execute("ALTER TABLE auth_security_events ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE auth_security_events FORCE ROW LEVEL SECURITY")
    op.execute("DROP POLICY IF EXISTS protrack_auth_event_insert ON auth_security_events")
    op.execute(
        f"""
        CREATE POLICY protrack_auth_event_insert ON auth_security_events
        FOR INSERT
        TO {role}
        WITH CHECK (
            reason_code IN ('user_not_found', 'ambiguous_email')
            AND email_fingerprint ~ '^[0-9a-f]{{64}}$'
        )
        """
    )
    op.execute(
        _function_sql(
            "protrack_auth_lookup_email",
            "p_email text",
            "lower(u.email) = lower(btrim(p_email))",
        )
    )
    op.execute(
        _function_sql(
            "protrack_auth_lookup_id",
            "p_user_id uuid",
            "u.id = p_user_id",
        )
    )
    op.execute(
        _function_sql(
            "protrack_auth_lookup_subject",
            "p_subject text",
            "u.sso_subject = p_subject",
        )
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_record_auth_event(
            p_reason text,
            p_fingerprint text,
            p_ip text,
            p_agent text
        )
        RETURNS void
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            IF p_reason NOT IN ('user_not_found', 'ambiguous_email') THEN
                RAISE EXCEPTION 'unsupported authentication event'
                    USING ERRCODE = '22023';
            END IF;
            IF p_fingerprint !~ '^[0-9a-f]{64}$' THEN
                RAISE EXCEPTION 'unsupported authentication event'
                    USING ERRCODE = '22023';
            END IF;
            INSERT INTO auth_security_events (
                id, occurred_at, reason_code, email_fingerprint, ip_address, user_agent
            )
            VALUES (
                gen_random_uuid(),
                now(),
                p_reason,
                p_fingerprint,
                left(p_ip, 45),
                left(p_agent, 255)
            );
        END;
        $$;
        """
    )
    for name, argument in (
        ("protrack_auth_lookup_email", "text"),
        ("protrack_auth_lookup_id", "uuid"),
        ("protrack_auth_lookup_subject", "text"),
        ("protrack_record_auth_event", "text, text, text, text"),
    ):
        op.execute(f"REVOKE ALL ON FUNCTION public.{name}({argument}) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION public.{name}({argument}) TO {role}")
        op.execute(
            f"ALTER FUNCTION public.{name}({argument}) OWNER TO protrack_migrator"
        )


def downgrade() -> None:
    raise RuntimeError(
        "Downgrade of 002_auth_lookup was not executed. "
        "Restore a backup instead of dropping identity functions in place."
    )
