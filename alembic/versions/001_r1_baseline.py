"""Greenfield baseline — ORM tables plus mandatory tenant RLS.

Revision ID: 001_r1_baseline
Revises:
Create Date: 2026-07-24

This revision builds a new PostgreSQL database from the current models and
installs row-level security for the application role. It does not dump or
load an existing Prosohm database.

Downgrade is refused. The previous downgrade dropped every table.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

from app.db.base import Base
from app.db.import_models import import_all_models
from app.db.pg_rls import apply_rls_policies, grant_runtime_privileges

import_all_models()

revision: str = "001_r1_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        raise RuntimeError(
            "001_r1_baseline is the PostgreSQL schema. "
            "SQLite keeps using startup schema sync and is not migrated by this revision."
        )
    Base.metadata.create_all(bind=bind)
    # Policies call this function. Revision 003 replaces the body with the
    # bind-table lookup. A new database has to be able to create the policies
    # before that revision runs.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.protrack_active_tenant()
        RETURNS uuid
        LANGUAGE sql
        STABLE
        AS $$ SELECT NULL::uuid $$
        """
    )
    apply_rls_policies(bind)
    grant_runtime_privileges(bind)


def downgrade() -> None:
    raise RuntimeError(
        "Downgrade of 001_r1_baseline is irreversible and was not executed. "
        "The previous implementation dropped every table. Restore a backup instead."
    )
