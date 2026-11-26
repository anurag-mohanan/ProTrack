"""Hold and resume keep history and do not move the due date unless asked."""

from datetime import date
from decimal import Decimal

from app.models.enums import ExecutionStatus
from app.models.models import User
from app.services.project_hold_service import place_project_on_hold, resume_project
from tests.conftest import IDS


def test_hold_then_resume_restores_status_and_keeps_due_date(session):
    from app.models.models import Project

    project = session.get(Project, IDS["project"])
    actor = session.get(User, IDS["user_anurag"])
    assert project is not None and actor is not None
    project.execution_status = ExecutionStatus.currently_being_worked_on
    project.due_date = date(2026, 12, 18)
    project.actual_hours = Decimal("0")
    session.commit()

    held = place_project_on_hold(
        session,
        project=project,
        actor=actor,
        reason="customer_delay",
        hold_date=date(2026, 11, 3),
        notes="Waiting on the customer.",
        expected_resumption_date=date(2026, 11, 20),
    )
    assert held.execution_status == ExecutionStatus.on_hold
    assert held.due_date == date(2026, 12, 18)

    resumed = resume_project(
        session,
        project=held,
        actor=actor,
        resumption_date=date(2026, 11, 18),
        notes="Inputs received.",
    )
    assert resumed.execution_status == ExecutionStatus.currently_being_worked_on
    assert resumed.due_date == date(2026, 12, 18)
