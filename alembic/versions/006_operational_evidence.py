"""Evidence and approval tables for the Phase 14 register.

Revision ID: 006_operational_evidence
Revises: 005_cutover_review
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

from app.db.import_models import import_all_models
from app.db.pg_rls import apply_rls_policies, grant_runtime_privileges

revision: str = "006_operational_evidence"
down_revision: Union[str, None] = "005_cutover_review"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        raise RuntimeError("006_operational_evidence applies to PostgreSQL only.")
    import_all_models()
    from app.db.base import Base
    from app.models.cutover_review import (
        CutoverApproval,
        CutoverEvidenceRequirement,
        CutoverEvidenceSubmission,
    )

    tables = [
        CutoverEvidenceRequirement.__table__,
        CutoverEvidenceSubmission.__table__,
        CutoverApproval.__table__,
    ]
    Base.metadata.create_all(bind, tables=tables)
    grant_runtime_privileges(bind)
    apply_rls_policies(bind)


def downgrade() -> None:
    raise RuntimeError(
        "Downgrade of 006_operational_evidence was not executed. Restore a backup instead."
    )
