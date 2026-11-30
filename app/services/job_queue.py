"""Durable background job queue (R1 — no Redis/Celery)."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.models import BackgroundJob

logger = logging.getLogger("protrack.jobs")

JOB_PROCESS_EMAIL_QUEUE = "process_email_queue"
JOB_HISTORICAL_IMPORT = "historical_import"
JOB_TIMESHEET_IMPORT = "timesheet_import"
JOB_CONTROL_TOWER_EVALUATION = "control_tower_evaluation"
JOB_AUTOMATION_SWEEP = "automation_sweep"
JOB_PREDICTION_RUN = "prediction_run"

STATUS_QUEUED = "queued"
STATUS_RUNNING = "running"
STATUS_SUCCEEDED = "succeeded"
STATUS_FAILED = "failed"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def enqueue_job(
    db: Session,
    *,
    job_type: str,
    payload: dict[str, Any] | None = None,
    max_attempts: int = 3,
    commit: bool = True,
) -> BackgroundJob:
    row = BackgroundJob(
        job_type=job_type,
        payload_json=json.dumps(payload or {}),
        status=STATUS_QUEUED,
        attempts=0,
        max_attempts=max_attempts,
        run_after=_utcnow(),
    )
    db.add(row)
    if commit:
        db.commit()
        db.refresh(row)
    else:
        db.flush()
    return row


def _payload(row: BackgroundJob) -> dict[str, Any]:
    try:
        data = json.loads(row.payload_json or "{}")
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def claim_next_job(db: Session) -> BackgroundJob | None:
    """Claim the oldest queued job.

    PostgreSQL asks the database for the next job id. The application does not
    pass a tenant id. SQLite still walks tenants with the ORM filter because
    it has no row-level security.
    """
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        return _claim_next_job_postgres(db)
    from app.db.tenant_filter import use_tenant, without_tenant_filter
    from app.models.commercial import Tenant

    now = _utcnow()
    with without_tenant_filter():
        tenant_ids = list(
            db.scalars(select(Tenant.id).where(Tenant.is_active.is_(True))).all()
        )
    for tid in tenant_ids:
        with use_tenant(tid):
            from app.db.pg_rls import sync_session_rls

            sync_session_rls(db)
            row = None
            try:
                row = db.scalar(
                    select(BackgroundJob)
                    .where(
                        BackgroundJob.status == STATUS_QUEUED,
                        BackgroundJob.run_after <= now,
                    )
                    .order_by(BackgroundJob.created_at.asc())
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
            except Exception:
                db.rollback()
                row = None
            if row is None:
                row = db.scalar(
                    select(BackgroundJob)
                    .where(
                        BackgroundJob.status == STATUS_QUEUED,
                        BackgroundJob.run_after <= now,
                    )
                    .order_by(BackgroundJob.created_at.asc())
                    .limit(1)
                )
            if row is None:
                continue
            row.status = STATUS_RUNNING
            row.attempts = int(row.attempts or 0) + 1
            row.started_at = now
            row.last_error = None
            db.add(row)
            db.commit()
            db.refresh(row)
            return row
    return None


def _claim_next_job_postgres(db: Session) -> BackgroundJob | None:
    """Claim one queued job without the caller naming a tenant."""
    from sqlalchemy import text

    from app.core.request_context import get_tenant_id, set_job_id, set_tenant_id
    from app.db.pg_rls import sync_session_rls

    now = _utcnow()
    previous_tenant = get_tenant_id()
    job_id = db.execute(text("SELECT public.protrack_next_queued_job_id()")).scalar()
    if job_id is None:
        return None
    set_job_id(job_id)
    sync_session_rls(db)
    from app.db.tenant_filter import without_tenant_filter

    with without_tenant_filter():
        row = db.get(BackgroundJob, job_id)
    if row is None or row.status != STATUS_QUEUED:
        set_job_id(None)
        return None
    set_tenant_id(row.tenant_id)
    row.status = STATUS_RUNNING
    row.attempts = int(row.attempts or 0) + 1
    row.started_at = now
    row.last_error = None
    db.add(row)
    db.commit()
    db.refresh(row)
    set_tenant_id(previous_tenant)
    return row


def _execute(db: Session, row: BackgroundJob) -> None:
    payload = _payload(row)
    if row.job_type == JOB_PROCESS_EMAIL_QUEUE:
        from app.services.email.engine import EmailService

        limit = int(payload.get("limit") or 50)
        EmailService(db).process_queue(limit=limit)
        return
    if row.job_type == JOB_HISTORICAL_IMPORT:
        from app.api.v1.imports import _execute_import_job

        _execute_import_job(
            str(payload["job_id"]),
            str(payload["upload_id"]),
            dry_run=bool(payload.get("dry_run")),
            duplicate_action=str(payload.get("duplicate_action") or "skip"),
            import_as_archived=bool(payload.get("import_as_archived")),
        )
        return
    if row.job_type == JOB_TIMESHEET_IMPORT:
        from uuid import UUID as _UUID

        from app.api.v1.timesheet_imports import (
            _build_context,
            _execute_timesheet_import_job,
        )
        from app.schemas.historical_timesheet_import import TimesheetImportRunRequest

        request_data = payload.get("request") or {}
        req = TimesheetImportRunRequest.model_validate(request_data)
        context = _build_context(req)
        _execute_timesheet_import_job(
            str(payload["job_id"]),
            str(payload["upload_id"]),
            dry_run=bool(payload.get("dry_run")),
            context=context,
            imported_by_id=_UUID(str(payload["imported_by_id"])),
        )
        return
    if row.job_type == JOB_CONTROL_TOWER_EVALUATION:
        from app.services.control_tower_service import (
            EvaluationInProgress,
            run_evaluation,
        )

        try:
            run_evaluation(db, trigger="job")
        except EvaluationInProgress:
            logger.info("Control Tower evaluation already running; job skipped")
        return
    if row.job_type == JOB_AUTOMATION_SWEEP:
        from app.services.automation.engine import run_sweeps

        logger.info("Automation sweep: %s", run_sweeps(db))
        return
    if row.job_type == JOB_PREDICTION_RUN:
        from app.services.predictive.engine import PredictionRunInProgress, run_predictions

        try:
            run_predictions(db, trigger="job")
        except PredictionRunInProgress:
            logger.info("Prediction run already in progress; job skipped")
        return
    raise ValueError(f"Unknown job type: {row.job_type}")



def complete_job(db: Session, row: BackgroundJob, *, error: str | None = None) -> None:
    now = _utcnow()
    if error:
        row.last_error = error[:2000]
        if int(row.attempts or 0) < int(row.max_attempts or 3):
            row.status = STATUS_QUEUED
            row.run_after = now
        else:
            row.status = STATUS_FAILED
            row.finished_at = now
    else:
        row.status = STATUS_SUCCEEDED
        row.finished_at = now
        row.last_error = None
    db.add(row)
    db.commit()


def _run_job(db: Session, row: BackgroundJob) -> None:
    """Execute one job in its own tenant and always restore the previous context."""
    from app.core.request_context import get_tenant_id, set_tenant_id
    from app.db.tenant_filter import MissingTenantContext, without_tenant_filter
    from app.models.commercial import Tenant

    previous = get_tenant_id()
    try:
        if row.tenant_id is None:
            raise MissingTenantContext("Background job has no tenant_id")
        with without_tenant_filter():
            tenant = db.get(Tenant, row.tenant_id)
        if tenant is None or not tenant.is_active:
            raise ValueError("Background job tenant is missing or inactive")
        set_tenant_id(row.tenant_id)
        from app.core.request_context import set_job_id
        from app.db.pg_rls import sync_session_rls

        set_job_id(row.id)
        sync_session_rls(db)
        _execute(db, row)
        complete_job(db, row)
    except Exception as exc:
        logger.exception("Background job %s failed: %s", row.id, exc)
        try:
            if row.tenant_id is not None:
                set_tenant_id(row.tenant_id)
                from app.core.request_context import set_job_id
                from app.db.pg_rls import sync_session_rls

                set_job_id(row.id)
                sync_session_rls(db)
            complete_job(db, row, error=str(exc))
        except Exception:
            logger.exception("Could not record failure for job %s", row.id)
    finally:
        from app.core.request_context import set_job_id

        set_job_id(None)
        set_tenant_id(previous)


def process_job_by_id(job_id: UUID | str) -> None:
    """Run a single queued job by id (used from FastAPI BackgroundTasks)."""
    from app.db.session import SessionLocal
    from app.db.tenant_filter import without_tenant_filter

    db = SessionLocal()
    try:
        uid = job_id if isinstance(job_id, UUID) else UUID(str(job_id))
        with without_tenant_filter():
            row = db.get(BackgroundJob, uid)
        if row is None:
            return
        if row.status not in {STATUS_QUEUED, STATUS_RUNNING}:
            return
        if row.status == STATUS_QUEUED:
            with without_tenant_filter():
                row.status = STATUS_RUNNING
                row.attempts = int(row.attempts or 0) + 1
                row.started_at = _utcnow()
                db.add(row)
                db.commit()
                db.refresh(row)
        _run_job(db, row)
    finally:
        db.close()


def process_one(db: Session) -> BackgroundJob | None:
    row = claim_next_job(db)
    if row is None:
        return None
    _run_job(db, row)
    return row


def process_due(db: Session, *, limit: int = 20) -> int:
    done = 0
    for _ in range(max(1, limit)):
        row = process_one(db)
        if row is None:
            break
        done += 1
    return done
