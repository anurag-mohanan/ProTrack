"""Narrow identity lookup that runs before a tenant is known.

PostgreSQL row-level security hides ``users`` until ``app.current_tenant_id``
is set, and login cannot know the tenant until it has read the user. The
lookup functions are SECURITY DEFINER routines owned by ``protrack_migrator``.
That role has BYPASSRLS. Each function returns only ``id`` and ``tenant_id``
for one email, one user id, or one SSO subject, and at most two rows so a
duplicate cannot be guessed into a tenant.

The API connection remains ``protrack_app``. Business tables keep their
tenant policies. This module does not grant a general exception on ``users``.

A session that can execute these functions learns the tenant id for an email,
user id, or SSO subject. That is required so login can set the transaction
tenant before row-level security allows the user row to be read. Hiding the
column would not close the path: the same role could bind that tenant and
read it. Closing it needs a separate authentication role whose credentials
are not available on the business connection. This module does not create
that role, because the API would then hold both passwords and the boundary
would be unchanged for a compromised application process.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.request_context import get_client_ip, get_user_agent, set_tenant_id
from app.crud.auth import normalize_email
from app.db.tenant_filter import without_tenant_filter
from app.models.auth_event import AuthSecurityEvent

logger = logging.getLogger("protrack.auth")

PRE_TENANT_REASONS = frozenset({"user_not_found", "ambiguous_email"})


def _is_postgres(db: Session) -> bool:
    bind = db.get_bind()
    return bind is not None and bind.dialect.name == "postgresql"


def lookup_identities(
    db: Session,
    *,
    email: str | None = None,
    user_id: UUID | None = None,
    subject: str | None = None,
) -> list[tuple[UUID, UUID]] | None:
    """Return matching ``(id, tenant_id)`` pairs.

    ``None`` means this is not PostgreSQL, so the caller uses the ORM without
    a database function. An empty list means the identity does not exist.
    """
    if not _is_postgres(db):
        return None
    if email is not None:
        statement = text(
            "SELECT id, tenant_id FROM protrack_auth_lookup_email(:email)"
        )
        params: dict[str, Any] = {"email": email}
    elif user_id is not None:
        statement = text(
            "SELECT id, tenant_id FROM protrack_auth_lookup_id(:user_id)"
        )
        params = {"user_id": user_id}
    elif subject is not None:
        statement = text(
            "SELECT id, tenant_id FROM protrack_auth_lookup_subject(:subject)"
        )
        params = {"subject": subject}
    else:
        raise ValueError("An email, user id, or SSO subject is required.")
    rows = db.execute(statement, params).all()
    return [(row[0], row[1]) for row in rows]


def bind_tenant_from_identity(
    db: Session,
    identities: list[tuple[UUID, UUID]] | None,
    *,
    token_tenant_id: UUID | None = None,
) -> UUID | None:
    """Set the request tenant from a single identity match.

    A token tenant that disagrees is rejected and does not change context.
    More than one match does not choose a tenant.
    """
    if identities is None:
        return None
    if len(identities) != 1:
        return None
    _user_id, tenant_id = identities[0]
    if token_tenant_id is not None and token_tenant_id != tenant_id:
        return None
    set_tenant_id(tenant_id)
    from app.db.pg_rls import sync_session_rls

    sync_session_rls(db)
    return tenant_id


def email_fingerprint(email: str) -> str:
    return hashlib.sha256(normalize_email(email).encode("utf-8")).hexdigest()


def record_pre_tenant_auth_failure(
    db: Session,
    *,
    email: str,
    reason: str,
) -> None:
    """Store an unattributed authentication failure without reading business tables.

    The raw email and the password are not written. A logging failure is
    recorded as a category and does not replace the caller's HTTP response.
    """
    reason_code = reason if reason in PRE_TENANT_REASONS else "user_not_found"
    fingerprint = email_fingerprint(email)
    ip_address = get_client_ip()
    user_agent = get_user_agent()
    try:
        if _is_postgres(db):
            db.execute(
                text(
                    "SELECT protrack_record_auth_event(:reason, :fingerprint, :ip, :agent)"
                ),
                {
                    "reason": reason_code,
                    "fingerprint": fingerprint,
                    "ip": ip_address,
                    "agent": (user_agent or "")[:255] or None,
                },
            )
            db.commit()
            return
        with without_tenant_filter():
            db.add(
                AuthSecurityEvent(
                    id=uuid.uuid4(),
                    reason_code=reason_code,
                    email_fingerprint=fingerprint,
                    ip_address=ip_address,
                    user_agent=(user_agent or "")[:255] or None,
                )
            )
            db.commit()
    except Exception:
        db.rollback()
        logger.warning(
            "Authentication event was not stored. category=auth_event_failed reason=%s",
            reason_code,
        )
