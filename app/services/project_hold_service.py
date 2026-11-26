"""Place a project on hold and resume it, with an activity-log lifecycle record.

Hold does not delete milestones or timesheets and does not move the approved
baseline or the current due date. Resume can set a revised due date explicitly.
"""

from __future__ import annotations

import json
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.models.enums import ActivityAction, EntityType, ExecutionStatus, NotificationType
from app.models.models import Activity, Project, User
from app.services.activity_service import log_activity
from app.services.notification_service import notify_users

HOLD_REASONS: tuple[str, ...] = (
    "customer_delay",
    "customer_feedback_pending",
    "missing_input",
    "resource_constraint",
    "engineering_issue",
    "commercial_issue",
    "management_decision",
    "other",
)

_CLOSED = frozenset({ExecutionStatus.completed, ExecutionStatus.cancelled})


def place_project_on_hold(
    db: Session,
    *,
    project: Project,
    actor: User,
    reason: str,
    hold_date: date,
    notes: str | None = None,
    expected_resumption_date: date | None = None,
) -> Project:
    if reason not in HOLD_REASONS:
        raise ProTrackValidationError("Choose a hold reason from the configured list.")
    if project.execution_status in _CLOSED:
        raise ProTrackValidationError("Completed or cancelled projects cannot be placed on hold.")
    if project.execution_status == ExecutionStatus.on_hold:
        raise ProTrackValidationError("This project is already on hold.")
    if expected_resumption_date is not None and expected_resumption_date < hold_date:
        raise ProTrackValidationError("Expected resumption cannot be before the hold date.")

    previous = project.execution_status
    project.execution_status = ExecutionStatus.on_hold
    db.add(project)
    db.commit()
    db.refresh(project)
    log_activity(
        db,
        user=actor,
        entity_type=EntityType.project,
        entity_id=project.id,
        action=ActivityAction.project_updated,
        old_value={"execution_status": previous.value},
        new_value={
            "event": "hold",
            "execution_status": ExecutionStatus.on_hold.value,
            "previous_status": previous.value,
            "reason": reason,
            "hold_date": hold_date.isoformat(),
            "notes": (notes or "").strip() or None,
            "expected_resumption_date": (
                expected_resumption_date.isoformat() if expected_resumption_date else None
            ),
        },
        module="projects",
        outcome="success",
    )
    _notify_owners(
        db,
        project,
        actor,
        title="Project placed on hold",
        message=f"{project.tool_number} was placed on hold ({reason.replace('_', ' ')}).",
    )
    return project


def resume_project(
    db: Session,
    *,
    project: Project,
    actor: User,
    resumption_date: date,
    notes: str | None = None,
    revised_due_date: date | None = None,
) -> Project:
    if project.execution_status != ExecutionStatus.on_hold:
        raise ProTrackValidationError("Only a project that is on hold can be resumed.")
    previous = _previous_status(db, project) or ExecutionStatus.currently_being_worked_on
    if previous in _CLOSED or previous == ExecutionStatus.on_hold:
        previous = ExecutionStatus.currently_being_worked_on
    original_due = project.due_date
    project.execution_status = previous
    if revised_due_date is not None:
        project.due_date = revised_due_date
    db.add(project)
    db.commit()
    db.refresh(project)
    log_activity(
        db,
        user=actor,
        entity_type=EntityType.project,
        entity_id=project.id,
        action=ActivityAction.project_updated,
        old_value={
            "execution_status": ExecutionStatus.on_hold.value,
            "due_date": original_due.isoformat() if original_due else None,
        },
        new_value={
            "event": "resume",
            "execution_status": previous.value,
            "resumption_date": resumption_date.isoformat(),
            "notes": (notes or "").strip() or None,
            "revised_due_date": revised_due_date.isoformat() if revised_due_date else None,
            "original_due_date": original_due.isoformat() if original_due else None,
        },
        module="projects",
        outcome="success",
    )
    _notify_owners(
        db,
        project,
        actor,
        title="Project resumed",
        message=f"{project.tool_number} was resumed on {resumption_date.isoformat()}.",
    )
    return project


def _previous_status(db: Session, project: Project) -> ExecutionStatus | None:
    rows = db.scalars(
        select(Activity)
        .where(
            Activity.entity_type == EntityType.project,
            Activity.entity_id == project.id,
            Activity.action == ActivityAction.project_updated,
        )
        .order_by(Activity.created_at.desc())
    ).all()
    for row in rows:
        payload = _json(row.new_value)
        if payload.get("event") != "hold":
            continue
        raw = payload.get("previous_status")
        try:
            return ExecutionStatus(str(raw))
        except ValueError:
            return None
    return None


def _json(value: object) -> dict:
    if isinstance(value, dict):
        return value
    if not isinstance(value, str) or not value.strip():
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _notify_owners(db: Session, project: Project, actor: User, *, title: str, message: str) -> None:
    ids = {project.design_leader_id, project.designer_id} - {None, actor.id}
    if not ids:
        return
    notify_users(
        db,
        user_ids=ids,
        notification_type=NotificationType.workflow_automation,
        title=title,
        message=message,
        entity_type=EntityType.project,
        entity_id=project.id,
    )
