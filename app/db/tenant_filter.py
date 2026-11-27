"""R10 M1c — ORM query-time tenant isolation.

Applies SELECT loader criteria for TenantMixin (+ FeatureFlag). Opt out via
``without_tenant_filter()`` or ``execution_options(skip_tenant_filter=True)``.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator
from uuid import UUID

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session, with_loader_criteria

from app.core.request_context import (
    get_job_id,
    get_tenant_id,
    get_user_id,
    set_job_id,
    set_tenant_id,
    set_user_id,
)

_skip_tenant_filter: ContextVar[bool] = ContextVar(
    "protrack_skip_tenant_filter", default=False
)
_registered = False

SKIP_TENANT_FILTER = "skip_tenant_filter"


class MissingTenantContext(RuntimeError):
    """Tenant-scoped data was used without an explicit tenant context."""


def resolve_effective_tenant_id() -> UUID:
    """Tenant set by authentication, a job, startup, or a test.

    Does not fall back to the Prosohm tenant. Callers that truly have no
    tenant must use ``without_tenant_filter()`` or set a context first.
    """
    tenant_id = get_tenant_id()
    if tenant_id is None:
        raise MissingTenantContext(
            "Tenant context is not set. Refusing to default to the Prosohm tenant."
        )
    return tenant_id


def require_tenant_id(explicit: UUID | None = None) -> UUID:
    """Explicit id, otherwise the active context. Never a silent default."""
    if explicit is not None:
        return explicit
    return resolve_effective_tenant_id()


@contextmanager
def use_tenant(tenant_id: UUID) -> Iterator[None]:
    """Set tenant context for a block and restore whatever was there before."""
    previous = get_tenant_id()
    set_tenant_id(tenant_id)
    try:
        yield
    finally:
        set_tenant_id(previous)


@contextmanager
def isolated_request_tenant() -> Iterator[None]:
    """Clear inherited context for one request and restore it afterwards.

    Authentication sets the user tenant inside the block. A missing or failed
    request does not leave that tenant in place, and does not keep a tenant
    inherited from startup.
    """
    previous = get_tenant_id()
    previous_user = get_user_id()
    previous_job = get_job_id()
    set_tenant_id(None)
    set_user_id(None)
    set_job_id(None)
    try:
        yield
    finally:
        set_tenant_id(previous)
        set_user_id(previous_user)
        set_job_id(previous_job)


@contextmanager
def without_tenant_filter() -> Iterator[None]:
    """Disable automatic tenant filtering in this context (seeds, rare admin)."""
    token = _skip_tenant_filter.set(True)
    try:
        yield
    finally:
        _skip_tenant_filter.reset(token)


def tenant_filter_skipped() -> bool:
    return bool(_skip_tenant_filter.get())


def _should_apply(execute_state) -> bool:
    if tenant_filter_skipped():
        return False
    if execute_state.execution_options.get(SKIP_TENANT_FILTER, False):
        return False
    if not execute_state.is_select:
        return False
    if execute_state.is_column_load:
        return False
    if execute_state.is_relationship_load:
        return False
    return True


def _apply_loader_criteria(execute_state, tenant_id: UUID) -> None:
    from app.models.commercial import FeatureFlag
    from app.models.mixins import TenantMixin

    # Closure variable (not a default-arg) so AnalyzedCode rebinds per execute.
    # Do not call functions inside the lambda — SQLAlchemy extracts bound values
    # from closure cells; a default-arg bake-in gets cached as Prosohm forever.
    tid = tenant_id

    execute_state.statement = execute_state.statement.options(
        with_loader_criteria(
            TenantMixin,
            lambda cls: cls.tenant_id == tid,
            include_aliases=True,
        ),
        with_loader_criteria(
            FeatureFlag,
            lambda cls: cls.tenant_id == tid,
            include_aliases=True,
        ),
    )


def _on_do_orm_execute(execute_state) -> None:
    if not _should_apply(execute_state):
        return
    _apply_loader_criteria(execute_state, resolve_effective_tenant_id())


def _on_before_flush(session: Session, _flush_context, _instances) -> None:
    if tenant_filter_skipped():
        return
    tid = resolve_effective_tenant_id()
    for obj in list(session.new) + list(session.dirty):
        state = inspect(obj)
        if state.transient or state.deleted:
            continue
        mapper = state.mapper
        if mapper is None or "tenant_id" not in mapper.columns:
            continue
        # Tenant registry rows are global.
        if mapper.class_.__name__ == "Tenant":
            continue
        obj_tid = getattr(obj, "tenant_id", None)
        if obj_tid is None:
            continue
        if obj_tid != tid:
            raise ValueError(
                f"{mapper.class_.__name__}.tenant_id={obj_tid} does not match "
                f"effective tenant {tid} (use without_tenant_filter() to opt out)"
            )


def register_tenant_filter() -> None:
    """Idempotent Session event registration."""
    global _registered
    if _registered:
        return
    event.listen(Session, "do_orm_execute", _on_do_orm_execute)
    event.listen(Session, "before_flush", _on_before_flush)
    _registered = True
