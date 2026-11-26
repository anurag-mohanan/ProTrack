"""Customer-facing weekly/monthly timesheet pack (Prosohm-style)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.non_productive_categories import is_leave_entry
from app.crud.dashboard import _decimal, _round_hours
from app.services.reporting.report_authorization import resolve_report_authority
from app.services.reporting.report_scope import ReportScopeForbidden
from app.crud.foundation import get_or_create_company_settings
from app.models.enums import TimesheetStatus, WorkCategory, WorkingModelCode
from app.models.models import (
    Customer,
    Project,
    Role,
    Timesheet,
    TimesheetEntry,
    User,
    WorkingModel,
)
from app.schemas.reporting import (
    CustomerTimesheetAssociateRow,
    CustomerTimesheetPackPayload,
    CustomerTimesheetToolRow,
    ReportPeriod,
)
from app.services.holiday_service import load_holiday_dates
from app.services.reporting.periods import build_report_period
from app.services.reporting.team_membership_windows import (
    entry_date_in_windows,
    membership_windows_for_teams,
    users_on_teams_during,
)
from app.services.reporting.timesheet_report_inclusion import (
    users_excluded_from_timesheet_reports,
)

class CustomerTimesheetScopeError(ValueError):
    """The pack contains a project that does not belong to the selected customer."""


# External customer packs use approved hours only. Draft and submitted effort
# stays in internal timesheet reports as provisional, never in a file shared
# with a customer. Rejected hours are excluded everywhere.
_PACK_STATUSES = frozenset({TimesheetStatus.approved})


def _pct(numerator: Decimal, denominator: Decimal) -> Decimal:
    if denominator <= 0:
        return Decimal("0")
    return (numerator * Decimal("100") / denominator).quantize(Decimal("0.01"))


def _iso_week_number(start: date) -> int:
    return int(start.isocalendar()[1])


def _customer_match_clause(customer_id: UUID):
    """Rows that belong to this customer and to nobody else.

    A project row counts only when the project customer is the selected customer
    and the entry is not tagged to a different customer. An entry with no project
    counts only when it is explicitly tagged to this customer. The old OR match
    included a row whenever either side matched, so Customer A's tag on Customer
    B's project appeared in both packs.
    """
    project_is_customer = and_(
        Project.customer_id == customer_id,
        or_(
            TimesheetEntry.customer_id.is_(None),
            TimesheetEntry.customer_id == customer_id,
        ),
    )
    unassigned_tagged = and_(
        TimesheetEntry.project_id.is_(None),
        TimesheetEntry.customer_id == customer_id,
        TimesheetEntry.work_category != WorkCategory.non_productive,
    )
    return or_(project_is_customer, unassigned_tagged)


def build_customer_timesheet_pack(
    db: Session,
    *,
    customer_id: UUID,
    current_user: User,
    period_type: str = "weekly",
    anchor: date | None = None,
    team_id: UUID | None = None,
) -> CustomerTimesheetPackPayload:
    if period_type not in ("weekly", "monthly"):
        period_type = "weekly"

    customer = db.get(Customer, customer_id)
    if customer is None:
        raise KeyError(f"Customer not found: {customer_id}")

    holidays = load_holiday_dates(
        db,
        (anchor or date.today()).replace(day=1) if period_type == "monthly" else (anchor or date.today()),
        anchor or date.today(),
    )
    period = build_report_period(period_type, anchor=anchor, holidays=holidays)
    company = get_or_create_company_settings(db)
    daily_hours = _decimal(company.default_working_hours_per_day)
    working_hours_target = _round_hours(Decimal(period.working_days) * daily_hours)

    scoped_user_ids = _scoped_user_ids(
        db,
        current_user,
        team_id=team_id,
        range_start=period.start_date,
        range_end=period.end_date,
    )
    membership_windows = None
    if team_id is not None:
        membership_windows = membership_windows_for_teams(
            db,
            frozenset({team_id}),
            range_start=period.start_date,
            range_end=period.end_date,
        )
    entries = _load_customer_entries(
        db,
        customer_id=customer_id,
        period=period,
        user_ids=scoped_user_ids,
        team_id=team_id,
        membership_windows=membership_windows,
    )

    associates = _build_associates(db, entries, working_hours_target)
    tools = _build_tool_rollup(entries)

    total_productive = sum((row.productive_hours for row in associates), Decimal("0"))
    total_np = sum((row.non_productive_hours for row in associates), Decimal("0"))
    total_hours = total_productive + total_np
    # Utilization vs team capacity for people who logged hours on this customer.
    expected_capacity = working_hours_target * Decimal(len(associates)) if associates else Decimal("0")
    overall_util = _pct(total_hours, expected_capacity)

    title = "WEEKLY TIME SHEET" if period_type == "weekly" else "MONTHLY TIME SHEET"
    return CustomerTimesheetPackPayload(
        report_id="customer-timesheet-pack",
        title=title,
        company_name=company.company_name or "Prosohm",
        customer_id=customer.id,
        customer_name=customer.name,
        period=period,
        week_number=_iso_week_number(period.start_date) if period_type == "weekly" else None,
        working_hours_target=working_hours_target,
        associates=associates,
        tools=tools,
        total_productive_hours=_round_hours(total_productive),
        total_non_productive_hours=_round_hours(total_np),
        total_hours=_round_hours(total_hours),
        overall_utilization_percent=overall_util,
    )


def _scoped_user_ids(
    db: Session,
    current_user: User,
    *,
    team_id: UUID | None,
    range_start: date,
    range_end: date,
) -> set[UUID] | None:
    """None = org-wide; set = restrict to these user IDs (membership during period)."""
    auth = resolve_report_authority(db, current_user)
    if auth.own_only:
        return {current_user.id}

    accessible = auth.team_ids
    if accessible is not None and team_id is not None and team_id not in accessible:
        raise ReportScopeForbidden("Team is outside your accessible scope")
    if accessible is None and team_id is None:
        return None

    if team_id is not None:
        team_filter = frozenset({team_id})
    else:
        team_filter = frozenset(accessible or ())

    if not team_filter:
        return set()

    overhead = _overhead_user_ids(db)
    excluded = users_excluded_from_timesheet_reports(db, team_ids=team_filter)
    members = users_on_teams_during(
        db, team_filter, range_start=range_start, range_end=range_end
    )
    return (members - overhead) - excluded


def _load_customer_entries(
    db: Session,
    *,
    customer_id: UUID,
    period: ReportPeriod,
    user_ids: set[UUID] | None,
    team_id: UUID | None = None,
    membership_windows: dict[UUID, list[tuple[date, date]]] | None = None,
) -> list[tuple[TimesheetEntry, User, Project | None]]:
    stmt = (
        select(TimesheetEntry, User, Project)
        .join(Timesheet, TimesheetEntry.timesheet_id == Timesheet.id)
        .join(User, Timesheet.user_id == User.id)
        .outerjoin(Project, TimesheetEntry.project_id == Project.id)
        .where(
            TimesheetEntry.is_deleted.is_(False),
            TimesheetEntry.entry_date >= period.start_date,
            TimesheetEntry.entry_date <= period.end_date,
            _customer_match_clause(customer_id),
            Timesheet.status.in_(tuple(_PACK_STATUSES)),
            User.is_active.is_(True),
            User.is_deleted.is_(False),
        )
        .order_by(User.first_name, User.last_name, TimesheetEntry.entry_date)
    )
    if user_ids is not None:
        if not user_ids and team_id is None:
            return []
        # Include hours from team members OR hours booked on projects owned by the selected team.
        if team_id is not None:
            member_ids = tuple(user_ids) if user_ids else ()
            if member_ids:
                stmt = stmt.where(
                    or_(
                        User.id.in_(member_ids),
                        Project.team_id == team_id,
                    )
                )
            else:
                stmt = stmt.where(Project.team_id == team_id)
        else:
            if not user_ids:
                return []
            stmt = stmt.where(User.id.in_(tuple(user_ids)))

    rows = db.execute(stmt).all()
    overhead_user_ids = _overhead_user_ids(db)
    excluded = users_excluded_from_timesheet_reports(
        db,
        team_ids=frozenset({team_id}) if team_id is not None else None,
    )
    skip = overhead_user_ids | excluded
    result: list[tuple[TimesheetEntry, User, Project | None]] = []
    for entry, user, project in rows:
        if user.id in skip:
            continue
        if membership_windows is not None and user.id in membership_windows:
            if not entry_date_in_windows(entry.entry_date, membership_windows[user.id]):
                continue
        elif membership_windows is not None and team_id is not None:
            # Non-member hours only when booked on this team's projects.
            if project is None or project.team_id != team_id:
                continue
        if project is not None and project.customer_id != customer_id:
            raise CustomerTimesheetScopeError(
                "Customer timesheet pack includes a project outside the selected customer."
            )
        if (
            project is not None
            and entry.customer_id is not None
            and entry.customer_id != customer_id
        ):
            raise CustomerTimesheetScopeError(
                "Customer timesheet pack includes an entry tagged to another customer."
            )
        result.append((entry, user, project))
    return result


def _overhead_user_ids(db: Session) -> set[UUID]:
    overhead_model_ids = set(
        db.scalars(
            select(WorkingModel.id).where(
                WorkingModel.strategy_key == WorkingModelCode.overheads,
            )
        ).all()
    )
    if not overhead_model_ids:
        return set()
    return set(
        db.scalars(
            select(User.id).where(User.default_working_model_id.in_(overhead_model_ids))
        ).all()
    )


def _build_associates(
    db: Session,
    entries: list[tuple[TimesheetEntry, User, Project | None]],
    working_hours_target: Decimal,
) -> list[CustomerTimesheetAssociateRow]:
    by_user: dict[UUID, dict] = {}
    role_names = {
        role.id: role.name
        for role in db.scalars(select(Role)).all()
    }

    for entry, user, _project in entries:
        bucket = by_user.setdefault(
            user.id,
            {
                "user": user,
                "productive": Decimal("0"),
                "np": Decimal("0"),
                "remarks": [],
            },
        )
        hours = _decimal(entry.hours)
        if is_leave_entry(entry):
            bucket["np"] += hours
            if entry.description:
                bucket["remarks"].append(entry.description.strip())
            continue
        if entry.work_category == WorkCategory.non_productive:
            bucket["np"] += hours
            if entry.description:
                bucket["remarks"].append(entry.description.strip())
        else:
            bucket["productive"] += hours
            if entry.description:
                bucket["remarks"].append(entry.description.strip())

    rows: list[CustomerTimesheetAssociateRow] = []
    for index, (_user_id, data) in enumerate(
        sorted(
            by_user.items(),
            key=lambda item: (
                item[1]["user"].first_name or "",
                item[1]["user"].last_name or "",
            ),
        ),
        start=1,
    ):
        user: User = data["user"]
        productive = _round_hours(data["productive"])
        np_hours = _round_hours(data["np"])
        total = _round_hours(productive + np_hours)
        designation = (user.designation or "").strip() or role_names.get(user.role_id, "")
        remarks = "; ".join(dict.fromkeys(r for r in data["remarks"] if r))[:500] or None
        rows.append(
            CustomerTimesheetAssociateRow(
                serial_no=index,
                user_id=user.id,
                associate_name=f"{user.first_name} {user.last_name}".strip(),
                designation=designation or None,
                productive_hours=productive,
                non_productive_hours=np_hours,
                total_hours=total,
                utilization_percent=_pct(total, working_hours_target),
                remarks=remarks,
            )
        )
    return rows


def _build_tool_rollup(
    entries: list[tuple[TimesheetEntry, User, Project | None]],
) -> list[CustomerTimesheetToolRow]:
    hours_by_tool: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    comments_by_tool: dict[str, list[str]] = defaultdict(list)

    for entry, _user, project in entries:
        if is_leave_entry(entry):
            tool = "LEAVE"
        elif entry.work_category == WorkCategory.non_productive and project is None:
            tool = "NON-PRODUCTIVE"
        else:
            tool = (project.tool_number if project is not None else None) or "UNASSIGNED"
        hours_by_tool[tool] += _decimal(entry.hours)
        if entry.description and entry.description.strip():
            comments_by_tool[tool].append(entry.description.strip())

    rows: list[CustomerTimesheetToolRow] = []
    for tool in sorted(hours_by_tool.keys()):
        comments = "; ".join(dict.fromkeys(comments_by_tool[tool]))[:500] or None
        rows.append(
            CustomerTimesheetToolRow(
                tool_number=tool,
                hours=_round_hours(hours_by_tool[tool]),
                comments=comments,
            )
        )
    return rows
