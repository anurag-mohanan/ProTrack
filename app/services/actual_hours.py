"""The authoritative definition of actual engineering hours.

Official actual hours are non-deleted timesheet entries on an **approved**
timesheet. Submitted hours are provisional: reported separately and never added
to the official figure. Draft and rejected hours are not actual hours. Billable
and non-billable entries both count toward total effort; billable effort is the
subset with ``is_billable``. See docs/PROTRACK_TIMESHEET_HOUR_DEFINITION.md.

Project actual hours are the sum of those approved entry hours linked to the
project, from every employee. Home team, department, and other organisational
assignment never exclude an hour. Project-team ownership decides which projects
a team report lists; it does not decide whose hours count. Each entry belongs to
one timesheet, so an edit, resubmission, or correction is counted once.

Every project, milestone, stage and person actual-hours query uses
``official_entry_clause`` so no module applies its own status filter.
Project totals use ``official_hours_by_project`` / ``official_period_hours_by_project``.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.models.enums import TimesheetStatus
from app.models.models import Project, Timesheet, TimesheetEntry

OFFICIAL_STATUSES = frozenset({TimesheetStatus.approved})
PROVISIONAL_STATUSES = frozenset({TimesheetStatus.submitted})
EXCLUDED_STATUSES = frozenset({TimesheetStatus.draft, TimesheetStatus.rejected})


def entries_on(statuses: frozenset[TimesheetStatus]) -> ColumnElement[bool]:
    """A non-deleted entry on a timesheet in one of ``statuses``. Each entry is matched at most once."""
    return and_(
        TimesheetEntry.is_deleted.is_(False),
        TimesheetEntry.timesheet_id.in_(select(Timesheet.id).where(Timesheet.status.in_(statuses))),
    )


def official_entry_clause() -> ColumnElement[bool]:
    """A non-deleted entry on an approved timesheet."""
    return entries_on(OFFICIAL_STATUSES)


def provisional_entry_clause() -> ColumnElement[bool]:
    """A non-deleted entry on a submitted (awaiting approval) timesheet."""
    return entries_on(PROVISIONAL_STATUSES)


def official_hours_by_project(db: Session, project_ids: list[UUID] | None = None) -> dict[UUID, Decimal]:
    """Approved hours grouped by project. Every employee is included; each entry once.

    No join to ``User``, ``Team``, or department is applied. A missing project id
    means that project has no approved hours.
    """
    return _official_hours_by_project(db, project_ids=project_ids)


def official_period_hours_by_project(
    db: Session,
    start: date,
    end: date,
    project_ids: list[UUID] | None = None,
) -> dict[UUID, Decimal]:
    """Approved hours in ``start``..``end``, grouped by project, from every employee."""
    return _official_hours_by_project(db, project_ids=project_ids, start=start, end=end)


def _official_hours_by_project(
    db: Session,
    *,
    project_ids: list[UUID] | None = None,
    start: date | None = None,
    end: date | None = None,
) -> dict[UUID, Decimal]:
    stmt = (
        select(TimesheetEntry.project_id, func.coalesce(func.sum(TimesheetEntry.hours), 0))
        .where(official_entry_clause(), TimesheetEntry.project_id.is_not(None))
        .group_by(TimesheetEntry.project_id)
    )
    if start is not None:
        stmt = stmt.where(TimesheetEntry.entry_date >= start)
    if end is not None:
        stmt = stmt.where(TimesheetEntry.entry_date <= end)
    if project_ids is not None:
        if not project_ids:
            return {}
        stmt = stmt.where(TimesheetEntry.project_id.in_(project_ids))
    return {project_id: Decimal(str(hours or 0)) for project_id, hours in db.execute(stmt).all()}


def reconcile_stored_actual_hours(db: Session) -> list[dict]:
    """Compare Project.actual_hours with the official approved sum. Does not write."""
    official = official_hours_by_project(db)
    rows = []
    for project in db.scalars(select(Project).where(Project.is_deleted.is_(False))).all():
        approved = official.get(project.id, Decimal("0"))
        stored = Decimal(str(project.actual_hours or 0))
        variance = stored - approved
        rows.append(
            {
                "project_id": project.id,
                "tool_number": project.tool_number,
                "part_description": project.part_description,
                "customer_id": project.customer_id,
                "approved_hours": approved,
                "stored_actual_hours": stored,
                "variance": variance,
                "status": "match" if variance == 0 else "mismatch",
            }
        )
    return rows


__all__ = [
    "EXCLUDED_STATUSES",
    "OFFICIAL_STATUSES",
    "PROVISIONAL_STATUSES",
    "entries_on",
    "official_entry_clause",
    "official_hours_by_project",
    "official_period_hours_by_project",
    "provisional_entry_clause",
    "reconcile_stored_actual_hours",
]
