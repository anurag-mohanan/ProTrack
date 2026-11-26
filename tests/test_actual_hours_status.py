"""Official actual hours ignore draft, submitted and rejected entries."""

from datetime import date
from decimal import Decimal

from app.models.enums import TimesheetStatus, WorkCategory
from app.models.models import Project, Timesheet, TimesheetEntry
from app.services.actual_hours import official_hours_by_project, reconcile_stored_actual_hours
from app.services.project_calculation_service import recalculate_project
from tests.conftest import IDS


def _entry(session, *, status: TimesheetStatus, hours: str, day: date):
    timesheet = Timesheet(user_id=IDS["user_binil"], week_start=day, status=status)
    session.add(timesheet)
    session.flush()
    session.add(
        TimesheetEntry(
            timesheet_id=timesheet.id,
            entry_date=day,
            hours=Decimal(hours),
            work_category=WorkCategory.productive,
            is_billable=True,
            project_id=IDS["project"],
            customer_id=IDS["customer"],
            description=status.value,
        )
    )


def test_only_approved_hours_are_official_and_stored(session):
    _entry(session, status=TimesheetStatus.draft, hours="3", day=date(2026, 6, 8))
    _entry(session, status=TimesheetStatus.submitted, hours="4", day=date(2026, 6, 9))
    _entry(session, status=TimesheetStatus.rejected, hours="5", day=date(2026, 6, 10))
    _entry(session, status=TimesheetStatus.approved, hours="6", day=date(2026, 6, 11))
    session.commit()

    official = official_hours_by_project(session, [IDS["project"]])
    assert official[IDS["project"]] == Decimal("6")

    project = recalculate_project(session, IDS["project"])
    assert project is not None
    assert project.actual_hours == Decimal("6.00")

    stored = session.get(Project, IDS["project"])
    stored.actual_hours = Decimal("99")
    session.commit()
    mismatch = [
        row for row in reconcile_stored_actual_hours(session) if row["project_id"] == IDS["project"]
    ]
    assert mismatch[0]["status"] == "mismatch"
    assert mismatch[0]["approved_hours"] == Decimal("6")
    assert mismatch[0]["variance"] == Decimal("93")
