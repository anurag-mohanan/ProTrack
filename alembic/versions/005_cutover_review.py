"""Review tables for the Phase 12 human decision workflow.

Revision ID: 005_cutover_review
Revises: 004_restrict_bind
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

from app.db.import_models import import_all_models
from app.db.pg_rls import apply_rls_policies, grant_runtime_privileges

revision: str = "005_cutover_review"
down_revision: Union[str, None] = "004_restrict_bind"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        raise RuntimeError("005_cutover_review applies to PostgreSQL only.")
    import_all_models()
    from app.db.base import Base
    from app.models.cutover_review import (
        CutoverReviewAudit,
        CutoverReviewDecision,
        CutoverReviewItem,
        CutoverReviewPackage,
    )

    tables = [
        CutoverReviewPackage.__table__,
        CutoverReviewItem.__table__,
        CutoverReviewDecision.__table__,
        CutoverReviewAudit.__table__,
    ]
    Base.metadata.create_all(bind, tables=tables)
    grant_runtime_privileges(bind)
    apply_rls_policies(bind)


def downgrade() -> None:
    raise RuntimeError(
        "Downgrade of 005_cutover_review was not executed. Restore a backup instead."
    )
