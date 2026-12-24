"""Project actual hours include every employee's approved hours, regardless of home team."""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.crud.team_reports import get_hours_by_team_report
from app.models.enums import ExecutionStatus, TeamRelationshipType, TimesheetStatus, WorkCategory
from app.models.models import OrgDepartment, Project, Team, TeamMember, Timesheet, TimesheetEntry, User
from app.services.actual_hours import official_hours_by_project, official_period_hours_by_project
from app.services.engineering_metrics_service import build_engineering_metrics_batch
from app.services.project_calculation_service import calculate_hours, recalculate_project
from app.services.project_contributor_service import get_project_contributors
from app.services.reporting.data_service import build_engineering_report
from app.services.reporting.designer_team_timesheet import build_designer_team_timesheet
from tests.conftest import IDS, login

WEEK = date(2026, 7, 6)
QUOTED = Decimal("80")


def _team(session, name: str) -> Team:
    team = Team(id=uuid.uuid4(), name=name, is_active=True)
    session.add(team)
    session.flush()
    return team


def _place(session, user: User, team: Team, department: OrgDepartment) -> None:
    user.team_id = team.id
    user.org_department_id = department.id
    session.add(
        TeamMember(
            team_id=team.id,
            user_id=user.id,
            relationship_type=TeamRelationshipType.member,
            is_primary=True,
        )
    )


def _entry(session, user_id, project: Project, hours: str, status: TimesheetStatus, day: int = 0) -> TimesheetEntry:
    week = WEEK + timedelta(weeks=day // 7)
    sheet = session.scalar(
        select(Timesheet).where(Timesheet.user_id == user_id, Timesheet.week_start == week)
    )
    if sheet is None:
        sheet = Timesheet(user_id=user_id, week_start=week, status=status)
        session.add(sheet)
        session.flush()
    else:
        sheet.status = status
    entry = TimesheetEntry(
        timesheet_id=sheet.id,
        entry_date=week + timedelta(days=day % 7),
        hours=Decimal(hours),
        work_category=WorkCategory.productive,
        is_billable=True,
        customer_id=project.customer_id,
        project_id=project.id,
    )
    session.add(entry)
    session.flush()
    return entry


def _seed(session):
    home = _team(session, "Actual Hours Home")
    other = _team(session, "Actual Hours Other")
    dept_a = OrgDepartment(id=uuid.uuid4(), code=f"AHA-{uuid.uuid4().hex[:6]}", name=f"Dept A {uuid.uuid4().hex[:4]}")
    dept_b = OrgDepartment(id=uuid.uuid4(), code=f"AHB-{uuid.uuid4().hex[:6]}", name=f"Dept B {uuid.uuid4().hex[:4]}")
    session.add_all([dept_a, dept_b])
    session.flush()

    owner = session.get(User, IDS["user_binil"])
    helper = session.get(User, IDS["user_ranjith"])
    assert owner is not None and helper is not None
    _place(session, owner, home, dept_a)
    _place(session, helper, other, dept_b)

    project = Project(
        id=uuid.uuid4(),
        tool_number=f"AH-{uuid.uuid4().hex[:6]}",
        part_description="Cross home team hours",
        customer_id=IDS["customer"],
        team_id=home.id,
        stream_id=IDS["stream"],
        quoted_hours=QUOTED,
        actual_hours=Decimal("0"),
        execution_status=ExecutionStatus.currently_being_worked_on,
        is_deleted=False,
        is_archived=False,
    )
    session.add(project)
    session.flush()

    owner_entry = _entry(session, owner.id, project, "10", TimesheetStatus.approved, day=0)
    _entry(session, helper.id, project, "7", TimesheetStatus.approved, day=1)
    _entry(session, helper.id, project, "3", TimesheetStatus.draft, day=8)
    _entry(session, helper.id, project, "2", TimesheetStatus.submitted, day=15)
    _entry(session, helper.id, project, "4", TimesheetStatus.rejected, day=22)
    session.commit()
    return home, other, owner, helper, project, owner_entry


def test_project_actual_hours_include_every_home_team(client, session):
    home, other, owner, helper, project, owner_entry = _seed(session)

    # Correction: the approved owner entry is edited in place and counted once.
    owner_entry.hours = Decimal("12")
    session.commit()

    official = Decimal("19")
    assert official_hours_by_project(session, [project.id])[project.id] == official
    assert calculate_hours(session, project).actual == official
    assert calculate_hours(session, project).quoted == QUOTED
    assert session.get(Project, project.id).quoted_hours == QUOTED

    metrics = build_engineering_metrics_batch(
        session, [project], finance_details_visible=False, today=WEEK
    )[project.id]
    assert metrics.actual.total_hours == official

    contributors = get_project_contributors(session, project.id)
    by_user = {row.user_id: Decimal(str(row.total_hours)) for row in contributors}
    assert by_user[owner.id] == Decimal("12")
    assert by_user[helper.id] == Decimal("7")
    assert sum(by_user.values(), Decimal("0")) == official

    report = build_engineering_report(session, period_type="weekly", anchor=WEEK)
    qva = next(row for row in report.quoted_vs_actual if row.project_id == project.id)
    assert qva.quoted_hours == QUOTED
    assert qva.actual_hours == official
    assert qva.variance_hours == official - QUOTED

    admin = session.get(User, IDS["user_admin"])
    team_sheet = build_designer_team_timesheet(
        session,
        current_user=admin,
        report_id="weekly-timesheet",
        anchor=WEEK,
        team_id=home.id,
    )
    project_rows = [row for row in team_sheet.projects if row.project_id == project.id]
    assert len(project_rows) == 1
    assert project_rows[0].actual_hours == official
    designer_hours = {row.user_id: row.total_hours for row in team_sheet.designers}
    assert designer_hours.get(owner.id) == Decimal("12")
    assert helper.id not in designer_hours

    company_sheet = build_designer_team_timesheet(
        session,
        current_user=admin,
        report_id="weekly-timesheet",
        anchor=WEEK,
    )
    company_rows = [row for row in company_sheet.projects if row.project_id == project.id]
    assert len(company_rows) == 1
    assert company_rows[0].actual_hours == official
    assert official_period_hours_by_project(session, WEEK, WEEK + timedelta(days=6), [project.id])[
        project.id
    ] == official

    # Stale cache must not hide the other home team's hours on the Planning Board.
    project.actual_hours = Decimal("0")
    session.commit()
    headers = login(client, "planning-board@prosohm.com")
    wall = client.get("/api/v1/ai/executive-wall", headers=headers).json()
    cards = [
        card
        for team in wall.get("teams_live", [])
        for card in team.get("projects", [])
        if card.get("project_id") == str(project.id)
    ]
    assert len(cards) == 1
    assert Decimal(str(cards[0]["actual_hours"])) == official
    assert Decimal(str(cards[0]["quoted_hours"])) == QUOTED

    detail = client.get(f"/api/v1/projects/{project.id}", headers=client.auth_headers)
    assert detail.status_code == 200, detail.text
    assert Decimal(str(detail.json()["actual_hours"])) == official
    assert Decimal(str(detail.json()["quoted_hours"])) == QUOTED

    recalculate_project(session, project.id)
    stored = session.get(Project, project.id)
    assert stored.actual_hours == official
    assert stored.quoted_hours == QUOTED

    team_hours = {
        row.team_id: row.actual_hours
        for row in get_hours_by_team_report(session, team_id=None)
        if row.team_id in {home.id, other.id}
    }
    assert team_hours[home.id] == official
    assert team_hours.get(other.id, Decimal("0")) == Decimal("0")
    assert team_hours[home.id] + team_hours.get(other.id, Decimal("0")) == official
