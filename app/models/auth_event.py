"""Pre-tenant authentication events.

These rows are not tenant business data. They record a failed login that
could not be attributed to a tenant, such as an unknown email. The table has
no ``tenant_id``. On PostgreSQL the application role may insert through a
fixed function and cannot read the rows back.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AuthSecurityEvent(Base):
    __tablename__ = "auth_security_events"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    reason_code: Mapped[str] = mapped_column(String(40), nullable=False)
    email_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(255))
