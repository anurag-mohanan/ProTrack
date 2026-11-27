"""OIDC user resolution — link-only (no auto-provision) for R10 spike."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.models import User


def resolve_user_for_oidc(
    db: Session,
    *,
    subject: str,
    email: str | None,
) -> tuple[User | None, str | None]:
    """Return (user, error_reason). Link-only: existing users only.

    Lookup is unscoped because SSO has no tenant yet. A single match becomes
    the request tenant. More than one match is rejected.
    """
    from app.core.request_context import set_tenant_id
    from app.db.auth_lookup import lookup_identities
    from app.db.tenant_filter import without_tenant_filter

    identities = lookup_identities(db, subject=subject)
    if identities is None:
        with without_tenant_filter():
            matches = list(
                db.scalars(select(User).where(User.sso_subject == subject)).all()
            )
    else:
        matches = []
        if len(identities) == 1:
            set_tenant_id(identities[0][1])
            from app.db.pg_rls import sync_session_rls

            sync_session_rls(db)
            found = db.get(User, identities[0][0])
            matches = [found] if found is not None else []
        elif len(identities) > 1:
            return None, "ambiguous_subject"
    if len(matches) > 1:
        return None, "ambiguous_subject"
    if len(matches) == 1:
        by_subject = matches[0]
        if not by_subject.is_active or by_subject.is_deleted or by_subject.is_archived:
            return None, "account_inactive"
        set_tenant_id(by_subject.tenant_id)
        return by_subject, None

    if not email:
        return None, "email_missing"
    email_identities = lookup_identities(db, email=email.lower())
    if email_identities is None:
        with without_tenant_filter():
            by_email_rows = list(
                db.scalars(select(User).where(User.email == email.lower())).all()
            )
    else:
        if len(email_identities) > 1:
            return None, "ambiguous_email"
        by_email_rows = []
        if len(email_identities) == 1:
            set_tenant_id(email_identities[0][1])
            from app.db.pg_rls import sync_session_rls

            sync_session_rls(db)
            found = db.get(User, email_identities[0][0])
            by_email_rows = [found] if found is not None else []
    if len(by_email_rows) > 1:
        return None, "ambiguous_email"
    if len(by_email_rows) == 1:
        by_email = by_email_rows[0]
        if not by_email.is_active or by_email.is_deleted or by_email.is_archived:
            return None, "account_inactive"
        if by_email.sso_subject and by_email.sso_subject != subject:
            return None, "sso_subject_conflict"
        set_tenant_id(by_email.tenant_id)
        by_email.sso_subject = subject
        db.add(by_email)
        db.flush()
        return by_email, None
    return None, "no_local_user"
