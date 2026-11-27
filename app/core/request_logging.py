"""Structured HTTP request/response logging for API diagnostics."""

from __future__ import annotations

import logging
import time
import traceback
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.request_context import set_request_context, set_tenant_id
from app.db.tenant_filter import isolated_request_tenant, without_tenant_filter

logger = logging.getLogger("protrack.api")


def _header_tenant_matches(request: Request, tenant_id) -> bool:
    header_tenant = (request.headers.get("x-tenant-id") or "").strip()
    if not header_tenant:
        return True
    from uuid import UUID

    try:
        requested = UUID(header_tenant)
    except ValueError:
        return False
    return requested == tenant_id


def _bind_authenticated_tenant(request: Request) -> None:
    """Set tenant on the request task before route code runs in a worker thread.

    ContextVar changes made inside a sync dependency do not reach the route.
    The tenant is taken from the user or API key, never from X-Tenant-Id.
    A token tenant that does not match the user is left unset so auth rejects it.
    On PostgreSQL the user id is resolved through the identity function first,
    because row-level security hides users until the tenant is known.
    """
    authorization = request.headers.get("authorization") or ""
    api_key = (request.headers.get("x-api-key") or "").strip()
    bearer = ""
    if authorization.lower().startswith("bearer "):
        bearer = authorization.split(" ", 1)[1].strip()
    raw_key = api_key or (bearer if bearer.startswith("pt_live_") else "")
    if not raw_key and not bearer:
        return

    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        if raw_key:
            from app.services.api_key_service import verify_api_key

            verify_api_key(db, raw_key)
            return

        from jwt.exceptions import InvalidTokenError

        from app.core.auth import decode_access_token
        from app.db.auth_lookup import lookup_identities
        from app.models.models import User

        try:
            payload = decode_access_token(bearer)
        except InvalidTokenError:
            return
        identities = lookup_identities(db, user_id=payload.sub)
        if identities is None:
            with without_tenant_filter():
                user = db.get(User, payload.sub)
            if user is None or not user.is_active or user.is_archived or user.is_deleted:
                return
            tenant_id = user.tenant_id
            if payload.tenant_id is not None and payload.tenant_id != tenant_id:
                return
        else:
            from app.db.auth_lookup import bind_tenant_from_identity

            tenant_id = bind_tenant_from_identity(
                db, identities, token_tenant_id=payload.tenant_id
            )
            if tenant_id is None:
                return
        if not _header_tenant_matches(request, tenant_id):
            return
        set_tenant_id(tenant_id)
    except Exception:
        logger.warning(
            "Could not bind tenant for %s category=auth_bind",
            request.url.path,
        )
    finally:
        db.close()


def _actor_label(request: Request) -> str:
    user = getattr(request.state, "user", None)
    if user is None:
        return "anonymous"
    try:
        from sqlalchemy import inspect as sa_inspect

        unloaded = sa_inspect(user).unloaded
    except Exception:
        return "unknown"
    first = None if "first_name" in unloaded else getattr(user, "first_name", None)
    last = None if "last_name" in unloaded else getattr(user, "last_name", None)
    email = None if "email" in unloaded else getattr(user, "email", None)
    name = " ".join(part for part in (first, last) if part).strip()
    if name:
        return name
    return email or "unknown"


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log endpoint, user, parameters, status, elapsed time, and exceptions."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not request.url.path.startswith("/api/"):
            return await call_next(request)

        # Populate per-request context for audit enrichment.
        client_ip = request.headers.get("x-forwarded-for")
        if client_ip:
            client_ip = client_ip.split(",")[0].strip()
        elif request.client is not None:
            client_ip = request.client.host
        set_request_context(client_ip, request.headers.get("user-agent"))

        # Tenant comes from the authenticated user, not from X-Tenant-Id.
        # The header is ignored here so a client cannot select another company.
        started = time.perf_counter()
        params = dict(request.query_params)
        actor = _actor_label(request)
        status_code = 500
        response: Response | None = None

        try:
            with isolated_request_tenant():
                _bind_authenticated_tenant(request)
                response = await call_next(request)
                status_code = response.status_code
                actor = _actor_label(request)
            return response
        except Exception:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            logger.error(
                "%s %s\nUser:\n%s\nParameters:\n%s\nElapsed:\n%dms\nStatus:\n%d\nException:\n%s",
                request.method,
                request.url.path,
                actor,
                params or "{}",
                elapsed_ms,
                status_code,
                traceback.format_exc(),
            )
            raise
        finally:
            if response is not None:
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                log_fn = logger.warning if status_code >= 400 else logger.info
                log_fn(
                    "%s %s | user=%s | params=%s | elapsed=%dms | status=%d",
                    request.method,
                    request.url.path,
                    actor,
                    params or "{}",
                    elapsed_ms,
                    status_code,
                )
