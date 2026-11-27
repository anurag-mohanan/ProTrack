"""PostgreSQL row-level security for tenant-owned tables.

Policies compare ``tenant_id`` with the transaction-local setting
``app.current_tenant_id``. There is no bypass flag. An empty or invalid
setting matches no rows. The application role is not the table owner and
must not have BYPASSRLS; table owners and superusers are not used to claim
that isolation works.

SQLite does not enforce these policies. The ORM filter remains the SQLite control.
"""

from __future__ import annotations

import logging
import os
from typing import Any
from uuid import UUID

from sqlalchemy import event, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session

from app.core.request_context import get_tenant_id
from app.db.tenant_filter import MissingTenantContext, resolve_effective_tenant_id
from app.db.tenant_scoped_tables import TENANT_SCOPED_TABLES

logger = logging.getLogger("protrack.pg_rls")

_after_begin_registered = False

# feature_flags is tenant-scoped but excluded from the original backfill catalog.
_RLS_EXTRA_TABLES = ("feature_flags",)

POLICY_NAME = "protrack_tenant_isolation"
APP_ROLE = os.getenv("PROTRACK_APP_ROLE", "protrack_app")


def pg_rls_enabled() -> bool:
    """Historical flag. PostgreSQL sessions always bind the tenant setting."""
    return os.getenv("PROTRACK_ENABLE_PG_RLS", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def pg_rls_force() -> bool:
    """FORCE RLS so a table owner is also constrained."""
    raw = os.getenv("PROTRACK_ENABLE_PG_RLS_FORCE", "true").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def rls_table_names() -> tuple[str, ...]:
    """Every mapped table that has tenant_id, plus the reviewed extra catalog.

    The static catalog is not the source of truth. Tables added in later
    models were missing from it, including assets, shifts, and assistant data.
    """
    from app.db.base import Base
    from app.db.import_models import import_all_models

    import_all_models()
    mapped = {
        table.name
        for table in Base.metadata.tables.values()
        if any(column.name == "tenant_id" for column in table.columns)
    }
    return tuple(sorted(mapped | set(TENANT_SCOPED_TABLES) | set(_RLS_EXTRA_TABLES)))


def _role_name(role: str) -> str:
    if not role or not role.replace("_", "").isalnum():
        raise RuntimeError("PROTRACK_APP_ROLE must be a plain PostgreSQL role name.")
    return role


def tenant_isolation_predicate() -> str:
    """Tenant comes from the bind table, not from a setting the application role can set.

    ``protrack_active_tenant()`` reads ``tenant_runtime_bind`` for this backend.
    The application role cannot insert into that table. ``set_config`` does not
    change the predicate. No tenant id is hardcoded.
    """
    return "public.protrack_active_tenant()"


def apply_rls_policies(connection: Connection, *, force: bool | None = None) -> int:
    """Enable and force RLS, then install a tenant policy for the application role."""
    if connection.dialect.name != "postgresql":
        return 0
    role = _role_name(APP_ROLE)
    use_force = pg_rls_force() if force is None else force
    predicate = tenant_isolation_predicate()
    touched = 0
    for table in rls_table_names():
        exists = connection.execute(
            text(
                "SELECT 1 FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_name = :t"
            ),
            {"t": table},
        ).scalar()
        if not exists:
            continue
        has_tenant = connection.execute(
            text(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = :t "
                "AND column_name = 'tenant_id'"
            ),
            {"t": table},
        ).scalar()
        if not has_tenant:
            continue
        connection.execute(text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))
        if use_force:
            connection.execute(text(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY'))
        connection.execute(text(f'DROP POLICY IF EXISTS {POLICY_NAME} ON "{table}"'))
        connection.execute(
            text(
                f"""
CREATE POLICY {POLICY_NAME} ON "{table}"
FOR ALL
TO {role}
USING (tenant_id = ({predicate}))
WITH CHECK (tenant_id = ({predicate}))
"""
            )
        )
        touched += 1
    return touched


def grant_runtime_privileges(connection: Connection) -> None:
    """Let the application role use tables it does not own."""
    if connection.dialect.name != "postgresql":
        return
    role = _role_name(APP_ROLE)
    present = connection.execute(
        text("SELECT 1 FROM pg_roles WHERE rolname = :role"),
        {"role": role},
    ).scalar()
    if not present:
        raise RuntimeError(
            f"PostgreSQL role {role} does not exist. "
            "Create protrack_migrator and protrack_app from deploy/postgres/init-roles.sql "
            "before running alembic upgrade. The application role must not own these tables."
        )
    connection.execute(text(f"GRANT USAGE ON SCHEMA public TO {role}"))
    connection.execute(
        text(
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
        )
    )
    connection.execute(
        text(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}")
    )


def set_rls_guc(
    connection: Connection,
    *,
    tenant_id: UUID | None = None,
    bypass: bool = False,
) -> None:
    """Bind this backend to one tenant for the current transaction.

    ``bypass`` is accepted so older callers keep working, and it is ignored.
    A missing user, job, and tenant clears the bind. An empty bind matches no rows.

    The policy does not read ``app.current_tenant_id``. Setting that custom
    variable no longer selects a tenant. The bind row is written only by
    security-definer functions. ``protrack_app`` cannot insert it directly.

    A session that can execute ``protrack_bind_tenant`` can still name a tenant.
    That is the remaining limit of one shared application role. HTTP requests
    prefer ``protrack_bind_user``, and jobs prefer ``protrack_bind_job``, so
    those paths do not send a tenant id into PostgreSQL.
    """
    del bypass
    if connection.dialect.name != "postgresql":
        return
    from app.core.request_context import get_job_id, get_user_id

    user_id = get_user_id()
    job_id = get_job_id()
    if user_id is None and job_id is None and tenant_id is None:
        try:
            tenant_id = resolve_effective_tenant_id()
        except MissingTenantContext:
            tenant_id = get_tenant_id()
    if job_id is not None:
        connection.execute(
            text("SELECT public.protrack_bind_job(CAST(:jid AS uuid))"),
            {"jid": str(job_id)},
        )
        return
    if user_id is not None:
        connection.execute(
            text("SELECT public.protrack_bind_user(CAST(:uid AS uuid))"),
            {"uid": str(user_id)},
        )
        return
    connection.execute(
        text("SELECT public.protrack_bind_tenant(CAST(:tid AS uuid))"),
        {"tid": None if tenant_id is None else str(tenant_id)},
    )


def sync_session_rls(session: Session, *, bypass: bool | None = None) -> None:
    """Apply the tenant setting on PostgreSQL. SQLite is unchanged."""
    del bypass
    bind = session.get_bind()
    if bind is None or bind.dialect.name != "postgresql":
        return
    set_rls_guc(session.connection())


def _on_after_begin(session: Session, _transaction: Any, connection: Connection) -> None:
    del session
    if connection.dialect.name != "postgresql":
        return
    set_rls_guc(connection)


def register_pg_rls_session_hooks() -> None:
    """Bind the tenant at the start of each transaction.

    The bind is overwritten or cleared in that transaction. A connection is
    not committed from the pool hook, because that commit expires objects the
    request session still holds.
    """
    global _after_begin_registered
    if _after_begin_registered:
        return
    event.listen(Session, "after_begin", _on_after_begin)
    _after_begin_registered = True


def ensure_pg_rls_on_engine(engine: Engine) -> None:
    """Install policies when this process is allowed to alter the schema.

    Normal API startup on PostgreSQL does not call this. Alembic does.
    """
    if engine.dialect.name != "postgresql":
        logger.info("PG RLS skipped; dialect is %s", engine.dialect.name)
        return
    with engine.begin() as connection:
        count = apply_rls_policies(connection)
    logger.info("PG RLS policies applied on %s tables (force=%s)", count, pg_rls_force())
