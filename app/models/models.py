from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from app.db.base import (
    Base,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Mapped,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    mapped_column,
    relationship,
)
from app.models.enums import (
    ActivityAction,
    DashboardProfile,
    DueDateCalculationMode,
    EmploymentType,
    EntityType,
    ExecutionStatus,
    MilestoneStatus,
    NonProductiveCodeCategory,
    NotificationType,
    ProjectHealth,
    ProjectComplexity,
    ProjectClassification,
    ProjectPriority,
    ProjectStage,
    SkillLevel,
    SkillProficiency,
    TaskTypeFunctionCategory,
    TeamRelationshipType,
    TemplateSchedulingMode,
    TimesheetStatus,
    UserAvailabilityStatus,
    UserType,
    WorkCategory,
    ContributionReason,
    PostCompletionWorkType,
    WorkingModelCode,
)
from app.models.mixins import TenantMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.foundation import Department, UserPreferences


class Role(Base, TimestampMixin, TenantMixin):
    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_roles_tenant_name"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    # Org hierarchy placement (standardized roles). Lower rank = more senior.
    org_department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org_departments.id"), nullable=True, index=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    parent_role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    users: Mapped[list[User]] = relationship(back_populates="role")
    org_department: Mapped[Optional["OrgDepartment"]] = relationship(
        foreign_keys=[org_department_id]
    )
    parent_role: Mapped[Optional["Role"]] = relationship(
        remote_side=[id], foreign_keys=[parent_role_id]
    )


class OperationalRoleType(Base, TimestampMixin, TenantMixin):
    """Configurable operational role classification for KPI participation."""

    __tablename__ = "operational_role_types"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_operational_role_types_tenant_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    dashboard_profile: Mapped[DashboardProfile] = mapped_column(
        Enum(DashboardProfile, name="dashboard_profile", native_enum=False),
        nullable=False,
        default=DashboardProfile.engineering,
    )
    default_kpi_engineering_productivity: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    default_kpi_capacity_planning: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    default_kpi_utilization: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    default_kpi_workload_planning: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    default_kpi_dashboard_productivity: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    users: Mapped[list["User"]] = relationship(back_populates="operational_role_type")


class User(Base, TimestampMixin, TenantMixin):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id"), nullable=False
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    designation: Mapped[Optional[str]] = mapped_column(String(100))
    manager_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    is_locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    deleted_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )
    org_department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org_departments.id"), nullable=True, index=True
    )
    working_hours_per_day: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), nullable=False, default=Decimal("8")
    )
    working_days: Mapped[str] = mapped_column(
        String(50), nullable=False, default="Mon,Tue,Wed,Thu,Fri"
    )
    employment_type: Mapped[Optional[EmploymentType]] = mapped_column(
        Enum(EmploymentType, name="employment_type", native_enum=False),
        nullable=True,
    )
    skill_level: Mapped[Optional[SkillLevel]] = mapped_column(
        Enum(SkillLevel, name="user_skill_level", native_enum=False),
        nullable=True,
    )
    joining_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    first_job_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    leaving_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    offboard_applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    stream_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("streams.id"), nullable=True, index=True
    )
    primary_tool: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    work_function: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    availability_status: Mapped[UserAvailabilityStatus] = mapped_column(
        Enum(UserAvailabilityStatus, name="user_availability_status", native_enum=False),
        nullable=False,
        default=UserAvailabilityStatus.available,
    )
    max_allocation_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    operational_role_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("operational_role_types.id"), nullable=True
    )
    kpi_engineering_productivity: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    kpi_capacity_planning: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    kpi_utilization: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    kpi_workload_planning: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    kpi_dashboard_productivity: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    requires_timesheet: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    requires_salary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    # Virtual/system accounts keep role access but are excluded from people
    # processes (HR headcount, shifts, IT allocation, timesheets, capacity).
    user_type: Mapped[UserType] = mapped_column(
        Enum(UserType, name="user_type", native_enum=False),
        nullable=False,
        default=UserType.employee,
        server_default=UserType.employee.value,
    )
    default_working_model_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("working_models.id"), nullable=True
    )
    module_access: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    special_permissions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    module_actions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # --- Security / authentication hardening (phase 50) ---
    password_changed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    # Bumped to invalidate all previously-issued JWTs (force logout / revoke).
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # --- MFA / SSO (design-only, future-ready; unused this pass) ---
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mfa_secret: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mfa_method: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    sso_subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)

    role: Mapped[Role] = relationship(back_populates="users")
    operational_role_type: Mapped[Optional[OperationalRoleType]] = relationship(
        back_populates="users"
    )
    default_working_model: Mapped[Optional["WorkingModel"]] = relationship(
        foreign_keys=[default_working_model_id]
    )
    manager: Mapped[Optional["User"]] = relationship(
        remote_side="User.id",
        foreign_keys=[manager_id],
    )
    preferences: Mapped[Optional["UserPreferences"]] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    department: Mapped[Optional["Department"]] = relationship(
        back_populates="users", foreign_keys=[department_id]
    )
    org_department: Mapped[Optional["OrgDepartment"]] = relationship(
        back_populates="users",
        foreign_keys=[org_department_id],
    )
    team: Mapped[Optional["Team"]] = relationship(
        foreign_keys=[team_id],
        back_populates="assigned_users",
    )
    timesheets: Mapped[list[Timesheet]] = relationship(
        back_populates="user", foreign_keys="Timesheet.user_id"
    )
    timesheets_approved: Mapped[list[Timesheet]] = relationship(
        back_populates="approver", foreign_keys="Timesheet.approved_by"
    )
    design_leader_projects: Mapped[list[Project]] = relationship(
        back_populates="design_leader",
        foreign_keys="Project.design_leader_id",
    )
    designed_projects: Mapped[list[Project]] = relationship(
        back_populates="designer",
        foreign_keys="Project.designer_id",
    )
    surfaced_projects: Mapped[list[Project]] = relationship(
        back_populates="surfacer",
        foreign_keys="Project.surfacer_id",
    )
    activities: Mapped[list[Activity]] = relationship(back_populates="user")
    notifications: Mapped[list[Notification]] = relationship(back_populates="user")
    team_memberships: Mapped[list[TeamMember]] = relationship(
        back_populates="user", foreign_keys="TeamMember.user_id"
    )
    performance_reviews: Mapped[list["PerformanceReviewSheet"]] = relationship(
        back_populates="employee",
        foreign_keys="PerformanceReviewSheet.employee_id",
    )
    performance_reviews_authored: Mapped[list["PerformanceReviewSheet"]] = relationship(
        back_populates="reviewer",
        foreign_keys="PerformanceReviewSheet.reviewer_id",
    )
    performance_review_cycles_created: Mapped[list["PerformanceReviewCycle"]] = relationship(
        back_populates="created_by",
        foreign_keys="PerformanceReviewCycle.created_by_id",
    )
    user_skills: Mapped[list["UserSkill"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", foreign_keys="UserSkill.user_id"
    )
    stream: Mapped[Optional["Stream"]] = relationship(
        foreign_keys="User.stream_id",
    )
    skill_ratings: Mapped[list["UserSkillRating"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="UserSkillRating.user_id",
    )


class WorkingModel(Base, TimestampMixin, TenantMixin):
    __tablename__ = "working_models"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_working_models_tenant_code"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    strategy_key: Mapped[WorkingModelCode] = mapped_column(
        Enum(WorkingModelCode, name="working_model_code", native_enum=False),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    customers: Mapped[list["Customer"]] = relationship(
        back_populates="default_working_model",
        foreign_keys="Customer.default_working_model_id",
    )
    users: Mapped[list["User"]] = relationship(
        back_populates="default_working_model",
        foreign_keys="User.default_working_model_id",
    )
    projects: Mapped[list["Project"]] = relationship(back_populates="working_model")


class Stream(Base, TimestampMixin, TenantMixin):
    __tablename__ = "streams"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_streams_tenant_name"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_post_completion_timesheet: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    use_project_prefix: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    use_project_numbering: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    project_number_prefix: Mapped[Optional[str]] = mapped_column(String(50))
    project_number_format: Mapped[Optional[str]] = mapped_column(String(100))
    next_project_sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    task_types: Mapped[list[TaskType]] = relationship(back_populates="stream")
    projects: Mapped[list[Project]] = relationship(back_populates="stream")
    stream_skills: Mapped[list["StreamSkill"]] = relationship(
        back_populates="stream", cascade="all, delete-orphan"
    )


class StreamSkill(Base, TimestampMixin, TenantMixin):
    """Technical skill column for a stream skill matrix (e.g. Mold Design)."""

    __tablename__ = "stream_skills"
    __table_args__ = (UniqueConstraint("stream_id", "name", name="uq_stream_skill_name"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    stream_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("streams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    stream: Mapped[Stream] = relationship(back_populates="stream_skills")
    ratings: Mapped[list["UserSkillRating"]] = relationship(
        back_populates="stream_skill", cascade="all, delete-orphan"
    )


class UserSkillRating(Base, TimestampMixin, TenantMixin):
    """Per-person proficiency on a stream skill (team skillset chart cell)."""

    __tablename__ = "user_skill_ratings"
    __table_args__ = (
        UniqueConstraint("user_id", "stream_skill_id", name="uq_user_stream_skill_rating"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stream_skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("stream_skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    proficiency: Mapped[SkillProficiency] = mapped_column(
        Enum(SkillProficiency, name="skill_proficiency", native_enum=False),
        nullable=False,
        default=SkillProficiency.learning,
    )
    assessed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    assessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship(
        back_populates="skill_ratings",
        foreign_keys=[user_id],
    )
    stream_skill: Mapped[StreamSkill] = relationship(back_populates="ratings")
    assessed_by: Mapped[Optional[User]] = relationship(foreign_keys=[assessed_by_id])


class OrgDepartment(Base, TimestampMixin, TenantMixin):
    """Company org units for the organization chart (Management, Engineering, …).

    Distinct from HR ``departments`` (Mold Design, Surfacing, …).
    """

    __tablename__ = "org_departments"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_org_departments_tenant_code"),
        UniqueConstraint("tenant_id", "name", name="uq_org_departments_tenant_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    colour: Mapped[str] = mapped_column(String(20), nullable=False, default="#1976d2")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    head_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    head_user: Mapped[Optional[User]] = relationship(foreign_keys=[head_user_id])
    teams: Mapped[list["Team"]] = relationship(back_populates="org_department")
    users: Mapped[list[User]] = relationship(
        back_populates="org_department",
        foreign_keys="User.org_department_id",
    )


class Team(Base, TimestampMixin, TenantMixin):
    __tablename__ = "teams"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_teams_tenant_name"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    team_lead_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    colour: Mapped[str] = mapped_column(String(20), nullable=False, default="#1976d2")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_post_completion_timesheet: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    projects_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="1"
    )
    # Future: offices, business units, companies (Part 12)
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    org_department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org_departments.id"), nullable=True, index=True
    )
    # R3 portfolio dimension — optional business unit label (e.g. Eng / Corporate).
    business_unit: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    team_lead: Mapped[Optional[User]] = relationship(
        foreign_keys=[team_lead_id]
    )
    org_department: Mapped[Optional[OrgDepartment]] = relationship(
        back_populates="teams",
        foreign_keys=[org_department_id],
    )
    assigned_users: Mapped[list[User]] = relationship(
        back_populates="team",
        foreign_keys="User.team_id",
    )
    members: Mapped[list[TeamMember]] = relationship(
        back_populates="team", cascade="all, delete-orphan"
    )
    projects: Mapped[list[Project]] = relationship(back_populates="team")


class TeamMember(Base, TimestampMixin, TenantMixin):
    __tablename__ = "team_members"
    __table_args__ = (UniqueConstraint("team_id", "user_id"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role_within_team: Mapped[Optional[str]] = mapped_column(String(100))
    relationship_type: Mapped[TeamRelationshipType] = mapped_column(
        Enum(TeamRelationshipType, name="team_relationship_type", native_enum=False),
        nullable=False,
        default=TeamRelationshipType.member,
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_billable_headcount: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    include_in_timesheet_reports: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )
    effective_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    team: Mapped[Team] = relationship(back_populates="members")
    user: Mapped[User] = relationship(foreign_keys=[user_id])


class TeamMembershipPeriod(Base, TimestampMixin, TenantMixin):
    """Primary-home history for finance — day-prorated salary by team."""

    __tablename__ = "team_membership_periods"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_billable_headcount: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    role_within_team: Mapped[Optional[str]] = mapped_column(String(100))
    relationship_type: Mapped[TeamRelationshipType] = mapped_column(
        Enum(TeamRelationshipType, name="team_relationship_type", native_enum=False),
        nullable=False,
        default=TeamRelationshipType.member,
    )
    notes: Mapped[Optional[str]] = mapped_column(String(255))

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    team: Mapped[Team] = relationship(foreign_keys=[team_id])


class PerformanceReviewTemplate(Base, TimestampMixin, TenantMixin):
    __tablename__ = "performance_review_templates"
    __table_args__ = (UniqueConstraint("tenant_id", "code", "version", name="uq_review_template_tenant_code_version"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="annual")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    rating_scale_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    structure_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class PerformanceReviewCycle(Base, TimestampMixin, TenantMixin):
    __tablename__ = "performance_review_cycles"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    review_year: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    kind: Mapped[str] = mapped_column(String(32), nullable=False, default="annual")
    template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("performance_review_templates.id"), nullable=True
    )
    calibration_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    created_by: Mapped[Optional[User]] = relationship(
        back_populates="performance_review_cycles_created",
        foreign_keys=[created_by_id],
    )
    template: Mapped[Optional[PerformanceReviewTemplate]] = relationship(
        foreign_keys=[template_id]
    )
    sheets: Mapped[list["PerformanceReviewSheet"]] = relationship(
        back_populates="cycle", cascade="all, delete-orphan"
    )


class PerformanceReviewSheet(Base, TimestampMixin, TenantMixin):
    __tablename__ = "performance_review_sheets"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    cycle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("performance_review_cycles.id"), nullable=True
    )
    template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("performance_review_templates.id"), nullable=True
    )
    template_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    employee_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    reviewer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True, index=True
    )
    period_label: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    stage: Mapped[str] = mapped_column(String(32), nullable=False, default="self")
    review_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    overall_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    employee_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    manager_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    strengths_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    improvement_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    career_goals: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    total_experience: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    industry_experience: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    review_period_start: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    review_period_end: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    self_submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    manager_submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    calibrated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finalized_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    calibrator_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    calibration_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    acknowledgement_signature: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    published_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    cycle: Mapped[Optional[PerformanceReviewCycle]] = relationship(back_populates="sheets")
    template: Mapped[Optional[PerformanceReviewTemplate]] = relationship(
        foreign_keys=[template_id]
    )
    employee: Mapped[User] = relationship(
        back_populates="performance_reviews",
        foreign_keys=[employee_id],
    )
    reviewer: Mapped[User] = relationship(
        back_populates="performance_reviews_authored",
        foreign_keys=[reviewer_id],
    )
    calibrator: Mapped[Optional[User]] = relationship(foreign_keys=[calibrator_id])
    published_by: Mapped[Optional[User]] = relationship(foreign_keys=[published_by_id])
    team: Mapped[Optional[Team]] = relationship(foreign_keys=[team_id])
    sections: Mapped[list["PerformanceReviewSection"]] = relationship(
        back_populates="sheet", cascade="all, delete-orphan"
    )
    projects: Mapped[list["PerformanceReviewProject"]] = relationship(
        back_populates="sheet", cascade="all, delete-orphan"
    )


class PerformanceReviewProject(Base, TimestampMixin, TenantMixin):
    __tablename__ = "performance_review_projects"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sheet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("performance_review_sheets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id"), nullable=True, index=True
    )
    tool_number: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    part_description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    customer_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    assignment_role: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    hours_logged: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    execution_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    project_stage: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    completed_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    contribution_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    achievement_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ownership_type: Mapped[str] = mapped_column(String(32), nullable=False, default="owned")
    tasks_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    complexity: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_auto_imported: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    sheet: Mapped[PerformanceReviewSheet] = relationship(back_populates="projects")
    project: Mapped[Optional["Project"]] = relationship(foreign_keys=[project_id])


class PerformanceReviewSection(Base, TimestampMixin, TenantMixin):
    __tablename__ = "performance_review_sections"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sheet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("performance_review_sheets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    employee_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewer_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    sheet: Mapped[PerformanceReviewSheet] = relationship(back_populates="sections")
    items: Mapped[list["PerformanceReviewItem"]] = relationship(
        back_populates="section", cascade="all, delete-orphan"
    )


class PerformanceReviewItem(Base, TimestampMixin, TenantMixin):
    __tablename__ = "performance_review_items"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("performance_review_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    guidance: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rating: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    employee_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    manager_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    section: Mapped[PerformanceReviewSection] = relationship(back_populates="items")


class Customer(Base, TimestampMixin, TenantMixin):
    __tablename__ = "customers"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_customers_tenant_code"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[Optional[str]] = mapped_column(String(20))
    address: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    default_project_template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_templates.id"), nullable=True
    )
    default_team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True
    )
    default_project_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_types.id"), nullable=True
    )
    default_working_model_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("working_models.id"), nullable=True
    )
    default_folder_structure: Mapped[Optional[str]] = mapped_column(String(500))
    due_date_calculation: Mapped[DueDateCalculationMode] = mapped_column(
        Enum(DueDateCalculationMode, name="due_date_calculation", native_enum=False),
        nullable=False,
        default=DueDateCalculationMode.from_start,
    )
    project_number_format: Mapped[Optional[str]] = mapped_column(String(100))
    project_number_prefix: Mapped[Optional[str]] = mapped_column(String(50))
    next_project_sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    default_currency_code: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    default_payment_terms: Mapped[Optional[str]] = mapped_column(String(100))
    default_payment_terms_days: Mapped[Optional[int]] = mapped_column(Integer)
    default_payment_model: Mapped[Optional[str]] = mapped_column(String(40))
    default_payment_terms_description: Mapped[Optional[str]] = mapped_column(String(500))
    country: Mapped[Optional[str]] = mapped_column(String(100))
    state: Mapped[Optional[str]] = mapped_column(String(100))
    city: Mapped[Optional[str]] = mapped_column(String(100))
    website: Mapped[Optional[str]] = mapped_column(String(255))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500))
    industry: Mapped[Optional[str]] = mapped_column(String(120))
    customer_since: Mapped[Optional[date]] = mapped_column(Date)
    tax_registration_number: Mapped[Optional[str]] = mapped_column(String(100))
    parent_customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=True
    )

    contacts: Mapped[list[Contact]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )
    payment_milestones: Mapped[list["CustomerPaymentMilestone"]] = relationship(
        back_populates="customer",
        cascade="all, delete-orphan",
        order_by="CustomerPaymentMilestone.sequence",
    )
    sales_profile: Mapped[Optional["CustomerSalesProfile"]] = relationship(
        back_populates="customer",
        cascade="all, delete-orphan",
        uselist=False,
    )
    projects: Mapped[list[Project]] = relationship(
        back_populates="customer", foreign_keys="Project.customer_id"
    )
    project_templates: Mapped[list[ProjectTemplate]] = relationship(
        back_populates="customer",
        foreign_keys="ProjectTemplate.customer_id",
    )
    timesheet_entries: Mapped[list[TimesheetEntry]] = relationship(
        back_populates="customer"
    )
    default_working_model: Mapped[Optional[WorkingModel]] = relationship(
        back_populates="customers",
        foreign_keys=[default_working_model_id],
    )


class Contact(Base, TimestampMixin, TenantMixin):
    __tablename__ = "contacts"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    job_title: Mapped[Optional[str]] = mapped_column(String(100))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500))
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    contact_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("contact_types.id"), nullable=True
    )

    customer: Mapped[Customer] = relationship(back_populates="contacts")
    contact_type: Mapped[Optional["ContactType"]] = relationship(
        back_populates="contacts"
    )
    projects: Mapped[list["Project"]] = relationship(back_populates="customer_contact")


class CustomerPaymentMilestone(Base, TimestampMixin, TenantMixin):
    """Default commercial payment milestone template for a customer."""

    __tablename__ = "customer_payment_milestones"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    percentage: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4))
    fixed_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 2))
    trigger_type: Mapped[str] = mapped_column(
        String(60), nullable=False, default="CUSTOM_EVENT"
    )
    trigger_description: Mapped[Optional[str]] = mapped_column(String(500))
    invoice_timing: Mapped[str] = mapped_column(
        String(40), nullable=False, default="ON_TRIGGER"
    )
    payment_timing: Mapped[str] = mapped_column(
        String(40), nullable=False, default="NET_DAYS"
    )
    payment_terms_days: Mapped[Optional[int]] = mapped_column(Integer)
    due_date_rule: Mapped[Optional[str]] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    customer: Mapped[Customer] = relationship(back_populates="payment_milestones")


class ProjectType(Base, TimestampMixin, TenantMixin):
    __tablename__ = "project_types"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_project_types_tenant_name"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Command Center: projects of this type land in this workstream when none assigned.
    default_workstream_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workstreams.id"), nullable=True
    )

    templates: Mapped[list[ProjectTemplate]] = relationship(
        back_populates="project_type"
    )
    projects: Mapped[list[Project]] = relationship(back_populates="project_type")


class ProjectSmallTaskType(Base, TimestampMixin, TenantMixin):
    """Configurable small-task types for project classification (Blockout, Feasibility, …)."""

    __tablename__ = "project_small_task_types"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_project_small_task_types_tenant_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    projects: Mapped[list["Project"]] = relationship(back_populates="small_task_type")


class ProjectTemplate(Base, TimestampMixin, TenantMixin):
    __tablename__ = "project_templates"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    project_type_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_types.id"), nullable=False
    )
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=True
    )
    default_team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True
    )
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Versioning: every revision of a template shares one family id; at most one
    # version per family is active and new projects always use that version.
    template_family_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    revision_note: Mapped[Optional[str]] = mapped_column(Text)
    scheduling_mode: Mapped[TemplateSchedulingMode] = mapped_column(
        Enum(TemplateSchedulingMode, name="template_scheduling_mode", native_enum=False),
        nullable=False,
        default=TemplateSchedulingMode.sequential,
        server_default=TemplateSchedulingMode.sequential.value,
    )
    activated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    project_type: Mapped[ProjectType] = relationship(back_populates="templates")
    customer: Mapped[Optional[Customer]] = relationship(
        back_populates="project_templates",
        foreign_keys=[customer_id],
    )
    default_team: Mapped[Optional[Team]] = relationship(
        foreign_keys=[default_team_id]
    )
    milestones: Mapped[list[ProjectTemplateMilestone]] = relationship(
        back_populates="template",
        cascade="all, delete-orphan",
        order_by="ProjectTemplateMilestone.sort_order",
    )
    projects: Mapped[list[Project]] = relationship(back_populates="project_template")


class ProjectTemplateMilestone(Base, TimestampMixin, TenantMixin):
    __tablename__ = "project_template_milestones"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_template_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_templates.id", ondelete="CASCADE"),
        nullable=False,
    )
    milestone_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    default_due_offset_days: Mapped[Optional[int]] = mapped_column(Integer)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    project_stage: Mapped[Optional[ProjectStage]] = mapped_column(
        Enum(ProjectStage, name="template_milestone_stage", native_enum=False),
        nullable=True,
    )
    estimated_hours: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2), nullable=True)
    assigned_role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    default_assigned_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    is_visible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # JSON list of sibling template-milestone ids that must finish first.
    depends_on_ids: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Same logical milestone across versions and copies of a template. Empty on rows
    # created before phase 110; readers fall back to ``id``.
    lineage_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )

    template: Mapped[ProjectTemplate] = relationship(back_populates="milestones")
    default_assigned_user: Mapped[Optional[User]] = relationship(
        foreign_keys=[default_assigned_user_id]
    )


class TaskType(Base, TimestampMixin, TenantMixin):
    __tablename__ = "task_types"
    __table_args__ = (UniqueConstraint("stream_id", "name"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    stream_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("streams.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_billable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    function_category: Mapped[TaskTypeFunctionCategory] = mapped_column(
        Enum(TaskTypeFunctionCategory, name="task_type_function_category", native_enum=False),
        nullable=False,
        default=TaskTypeFunctionCategory.engineering,
    )

    stream: Mapped[Stream] = relationship(back_populates="task_types")
    timesheet_entries: Mapped[list[TimesheetEntry]] = relationship(
        back_populates="task_type"
    )


class Project(Base, TimestampMixin, TenantMixin):
    __tablename__ = "projects"
    __table_args__ = (
        UniqueConstraint("tenant_id", "tool_number", name="uq_projects_tenant_tool_number"),
        UniqueConstraint("tenant_id", "code", name="uq_projects_tenant_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tool_number: Mapped[str] = mapped_column(String(50), nullable=False)
    part_description: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=False
    )
    customer_contact_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("contacts.id"), nullable=True
    )
    design_leader_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    designer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    surfacer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    stream_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("streams.id"), nullable=True
    )
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True
    )
    project_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_types.id"), nullable=True
    )
    project_template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_templates.id"), nullable=True
    )
    # Incremented by every template reconciliation; a stale preview cannot be applied.
    milestone_plan_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    working_model_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("working_models.id"), nullable=True
    )
    code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    quoted_hours: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), nullable=False, default=Decimal("0")
    )
    current_planned_hours: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), nullable=False, default=Decimal("0")
    )
    actual_hours: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), nullable=False, default=Decimal("0")
    )
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    # --- Schedule: start, approved baseline, forecast and actual are kept apart ---
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=True, index=True
    )
    baseline_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    baseline_completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    baseline_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    forecast_completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    forecast_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    forecast_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    forecast_calculated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    actual_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    execution_status: Mapped[ExecutionStatus] = mapped_column(
        "status",
        Enum(ExecutionStatus, name="project_status", native_enum=False),
        nullable=False,
        default=ExecutionStatus.planning,
    )
    project_stage: Mapped[ProjectStage] = mapped_column(
        Enum(ProjectStage, name="project_stage", native_enum=False),
        nullable=False,
        default=ProjectStage.preliminary,
    )
    health: Mapped[ProjectHealth] = mapped_column(
        Enum(ProjectHealth, name="project_health", native_enum=True),
        nullable=False,
        default=ProjectHealth.green,
    )
    priority: Mapped[ProjectPriority] = mapped_column(
        Enum(ProjectPriority, name="project_priority", native_enum=False),
        nullable=False,
        default=ProjectPriority.medium,
    )
    complexity: Mapped[ProjectComplexity] = mapped_column(
        Enum(ProjectComplexity, name="project_complexity", native_enum=False),
        nullable=False,
        default=ProjectComplexity.medium,
    )
    project_classification: Mapped[ProjectClassification] = mapped_column(
        Enum(ProjectClassification, name="project_classification", native_enum=False),
        nullable=False,
        default=ProjectClassification.unclassified,
    )
    small_task_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("project_small_task_types.id"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)
    work_order_number: Mapped[Optional[str]] = mapped_column(String(100))
    press_tonnage: Mapped[Optional[str]] = mapped_column(String(50))
    plastic_material: Mapped[Optional[str]] = mapped_column(String(150))
    cavity_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tool_type: Mapped[Optional[str]] = mapped_column(String(100))
    customer_specs: Mapped[Optional[str]] = mapped_column(Text)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    archived_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    deleted_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    project_folder_path: Mapped[Optional[str]] = mapped_column(String(500))
    cad_folder_path: Mapped[Optional[str]] = mapped_column(String(500))
    released_folder_path: Mapped[Optional[str]] = mapped_column(String(500))
    # R4: opt-in QA acknowledgement before milestone complete
    qa_gate_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )

    customer: Mapped[Customer] = relationship(
        back_populates="projects", foreign_keys=[customer_id]
    )
    end_customer: Mapped[Optional[Customer]] = relationship(foreign_keys=[end_customer_id])
    customer_contact: Mapped[Contact] = relationship(back_populates="projects")
    design_leader: Mapped[User] = relationship(
        back_populates="design_leader_projects", foreign_keys=[design_leader_id]
    )
    designer: Mapped[Optional[User]] = relationship(
        back_populates="designed_projects", foreign_keys=[designer_id]
    )
    surfacer: Mapped[Optional[User]] = relationship(
        back_populates="surfaced_projects", foreign_keys=[surfacer_id]
    )
    stream: Mapped[Stream] = relationship(back_populates="projects")
    team: Mapped[Optional[Team]] = relationship(back_populates="projects")
    project_type: Mapped[Optional[ProjectType]] = relationship(
        back_populates="projects"
    )
    small_task_type: Mapped[Optional[ProjectSmallTaskType]] = relationship(
        back_populates="projects"
    )
    project_template: Mapped[Optional[ProjectTemplate]] = relationship(
        back_populates="projects"
    )
    working_model: Mapped[Optional[WorkingModel]] = relationship(back_populates="projects")
    milestones: Mapped[list[Milestone]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    timesheet_entries: Mapped[list[TimesheetEntry]] = relationship(
        back_populates="project"
    )
    decisions: Mapped[list["ProjectDecision"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    engineering_changes: Mapped[list["EngineeringChange"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    workstream_links: Mapped[list["ProjectWorkstream"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Milestone(Base, TimestampMixin, TenantMixin):
    __tablename__ = "milestones"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[MilestoneStatus] = mapped_column(
        Enum(MilestoneStatus, name="milestone_status", native_enum=True),
        nullable=False,
        default=MilestoneStatus.not_started,
    )
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True)
    )
    completed_date: Mapped[Optional[date]] = mapped_column(Date)
    planned_hours: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), nullable=False, default=Decimal("0")
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    assigned_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    assignment_manual: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # R4: set true when QA checklist acknowledged at complete time
    qa_acknowledged: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    is_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="1"
    )
    project_stage: Mapped[Optional[ProjectStage]] = mapped_column(
        Enum(ProjectStage, name="milestone_project_stage", native_enum=False),
        nullable=True,
    )
    template_milestone_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    # JSON list of milestone ids (same project) that must finish first.
    depends_on_ids: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Estimates: original is set once at generation; planned_hours is the current approved.
    original_planned_hours: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2), nullable=True)
    estimate_basis: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    baseline_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    baseline_finish_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    forecast_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    forecast_finish_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    actual_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    override_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    override_finish_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    override_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    override_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    override_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    # Record lifecycle, separate from the workflow ``status``: merged, superseded and
    # archived milestones keep their status and completion evidence but no longer
    # count in progress, schedules or reports. See app.services.milestone_lifecycle.
    lifecycle_state: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active", index=True
    )
    merged_into_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("milestones.id"), nullable=True, index=True
    )
    lifecycle_changed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    lifecycle_changed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    lifecycle_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Reconciliation that added this milestone or last changed its lifecycle.
    reconciliation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )

    project: Mapped[Project] = relationship(back_populates="milestones")
    assigned_user: Mapped[Optional[User]] = relationship(
        foreign_keys=[assigned_user_id]
    )
    timesheet_entries: Mapped[list[TimesheetEntry]] = relationship(
        back_populates="milestone"
    )

    @property
    def is_active_record(self) -> bool:
        return (self.lifecycle_state or "active") == "active"


class ProjectStageEstimate(Base, TimestampMixin, TenantMixin):
    """Planned effort per project stage. ``original_hours`` is never overwritten."""

    __tablename__ = "project_stage_estimates"
    __table_args__ = (
        UniqueConstraint("project_id", "stage", name="uq_project_stage_estimates_stage"),
        CheckConstraint("original_hours >= 0", name="ck_project_stage_estimates_original"),
        CheckConstraint("current_hours >= 0", name="ck_project_stage_estimates_current"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage: Mapped[ProjectStage] = mapped_column(
        Enum(ProjectStage, name="project_stage_estimate_stage", native_enum=False),
        nullable=False,
    )
    original_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    current_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class ProjectEstimateRevision(Base, TimestampMixin, TenantMixin):
    """Audit trail for approved changes to a stage's current estimate."""

    __tablename__ = "project_estimate_revisions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage: Mapped[ProjectStage] = mapped_column(
        Enum(ProjectStage, name="project_estimate_revision_stage", native_enum=False),
        nullable=False,
    )
    previous_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    new_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    revised_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    revised_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class ProjectBaselineRevision(Base, TimestampMixin, TenantMixin):
    """Who approved a baseline, when and why — with the milestone dates it replaced."""

    __tablename__ = "project_baseline_revisions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    previous_completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    new_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    new_completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    previous_milestones_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    revised_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    revised_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class ProjectStageHistory(Base, TimestampMixin, TenantMixin):
    """Audit trail when Project.project_stage changes (auto or manual)."""

    __tablename__ = "project_stage_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_stage: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    new_stage: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    trigger: Mapped[str] = mapped_column(String(40), nullable=False)
    triggered_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    related_milestone_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("milestones.id"), nullable=True
    )
    reason: Mapped[Optional[str]] = mapped_column(Text)

    project: Mapped[Project] = relationship()
    triggered_by: Mapped[Optional[User]] = relationship(
        foreign_keys=[triggered_by_user_id]
    )
    related_milestone: Mapped[Optional[Milestone]] = relationship(
        foreign_keys=[related_milestone_id]
    )


class NonProductiveCode(Base, TimestampMixin, TenantMixin):
    __tablename__ = "non_productive_codes"
    __table_args__ = (UniqueConstraint("tenant_id", "code", name="uq_non_productive_codes_tenant_code"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[NonProductiveCodeCategory] = mapped_column(
        Enum(
            NonProductiveCodeCategory,
            name="non_productive_code_category",
            native_enum=False,
        ),
        nullable=False,
        default=NonProductiveCodeCategory.non_productive,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    timesheet_entries: Mapped[list[TimesheetEntry]] = relationship(
        back_populates="non_productive_code"
    )


class Timesheet(Base, TimestampMixin, TenantMixin):
    __tablename__ = "timesheets"
    __table_args__ = (UniqueConstraint("user_id", "week_start"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[TimesheetStatus] = mapped_column(
        Enum(TimesheetStatus, name="timesheet_status", native_enum=True),
        nullable=False,
        default=TimesheetStatus.draft,
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id")
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    approval_comments: Mapped[Optional[str]] = mapped_column(Text)

    user: Mapped[User] = relationship(
        back_populates="timesheets", foreign_keys=[user_id]
    )
    approver: Mapped[Optional[User]] = relationship(
        back_populates="timesheets_approved", foreign_keys=[approved_by]
    )
    entries: Mapped[list[TimesheetEntry]] = relationship(
        back_populates="timesheet", cascade="all, delete-orphan"
    )


class TimesheetEntry(Base, TimestampMixin, TenantMixin):
    __tablename__ = "timesheet_entries"
    __table_args__ = (
        CheckConstraint("hours >= 0 AND hours <= 24", name="ck_timesheet_entry_hours"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    timesheet_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("timesheets.id", ondelete="CASCADE"),
        nullable=False,
    )
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id"), nullable=True
    )
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id"), nullable=True
    )
    task_type_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("task_types.id")
    )
    milestone_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("milestones.id")
    )
    non_productive_code_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("non_productive_codes.id")
    )
    work_category: Mapped[WorkCategory] = mapped_column(
        Enum(WorkCategory, name="work_category", native_enum=True),
        nullable=False,
        default=WorkCategory.productive,
    )
    is_billable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    leave_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    hours: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    contribution_reason: Mapped[Optional[ContributionReason]] = mapped_column(
        Enum(ContributionReason, name="contribution_reason", native_enum=False),
        nullable=True,
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    deleted_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    delete_reason: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    home_team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True, index=True
    )
    post_completion_type: Mapped[Optional[PostCompletionWorkType]] = mapped_column(
        Enum(
            PostCompletionWorkType,
            name="post_completion_work_type",
            native_enum=False,
        ),
        nullable=True,
        index=True,
    )

    timesheet: Mapped[Timesheet] = relationship(back_populates="entries")
    project: Mapped[Optional[Project]] = relationship(back_populates="timesheet_entries")
    customer: Mapped[Optional[Customer]] = relationship(back_populates="timesheet_entries")
    task_type: Mapped[Optional[TaskType]] = relationship(
        back_populates="timesheet_entries"
    )
    milestone: Mapped[Optional[Milestone]] = relationship(
        back_populates="timesheet_entries"
    )
    non_productive_code: Mapped[Optional[NonProductiveCode]] = relationship(
        back_populates="timesheet_entries"
    )


class TimesheetEntryDeletionLog(Base, TimestampMixin, TenantMixin):
    __tablename__ = "timesheet_entry_deletion_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    entry_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    designer_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    designer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    tool_number: Mapped[Optional[str]] = mapped_column(String(100))
    task_name: Mapped[Optional[str]] = mapped_column(String(120))
    hours: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    is_billable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    deleted_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    reason: Mapped[str] = mapped_column(String(100), nullable=False, default="User Deleted")
    restored_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    restored_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class TimesheetImportHistory(Base, TimestampMixin, TenantMixin):
    __tablename__ = "timesheet_import_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    imported_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    designer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    designer_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id")
    )
    week_start: Mapped[Optional[date]] = mapped_column(Date)
    date_range_label: Mapped[Optional[str]] = mapped_column(String(80))
    rows_read: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_imported: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="completed")
    upload_id: Mapped[Optional[str]] = mapped_column(String(64))
    log_json: Mapped[Optional[str]] = mapped_column(Text)

    imported_by: Mapped[User] = relationship(foreign_keys=[imported_by_id])
    designer_user: Mapped[Optional[User]] = relationship(foreign_keys=[designer_user_id])


class Activity(Base, TimestampMixin, TenantMixin):
    __tablename__ = "activities"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    entity_type: Mapped[EntityType] = mapped_column(
        Enum(EntityType, name="entity_type", native_enum=True),
        nullable=False,
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    action: Mapped[ActivityAction] = mapped_column(
        Enum(ActivityAction, name="activity_action", native_enum=True),
        nullable=False,
    )
    old_value: Mapped[Optional[str]] = mapped_column(Text)
    new_value: Mapped[Optional[str]] = mapped_column(Text)
    # --- Audit enrichment (phase 50) ---
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    outcome: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    module: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    user: Mapped[Optional[User]] = relationship(back_populates="activities")


class PasswordHistory(Base, TenantMixin):
    """Historical password hashes, used to block password reuse."""

    __tablename__ = "password_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(UTC)
    )


class SecurityPolicySetting(Base, TenantMixin):
    """Singleton, admin-editable security policy overrides.

    NULL columns fall back to the environment/config defaults, so an unset
    policy behaves exactly like the shipped defaults.
    """

    __tablename__ = "security_policy_settings"
    __table_args__ = (UniqueConstraint("tenant_id", name="uq_security_policy_settings_tenant"),)

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    password_min_length: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    password_expiry_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    password_history_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    lockout_max_failed_attempts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    lockout_duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    session_idle_timeout_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    audit_retention_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    require_sso_for_admins: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    updated_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class LoginSession(Base, TenantMixin):
    """A record of an issued login session for active-device visibility.

    ProTrack auth is stateless JWT; this table is an audit/visibility layer and
    the basis for remote termination (revocation is enforced by bumping
    ``User.token_version``, which this row records for comparison).
    """

    __tablename__ = "login_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(UTC)
    )
    last_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Notification(Base, TimestampMixin, TenantMixin):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    notification_type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, name="notification_type", native_enum=True),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[Optional[EntityType]] = mapped_column(
        Enum(EntityType, name="notification_entity_type", native_enum=True),
        nullable=True,
    )
    entity_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="notifications")


class UserWorkingModelPeriod(Base, TimestampMixin, TenantMixin):
    """Dated person-level billing / working-model history (apply-forward)."""

    __tablename__ = "user_working_model_periods"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    working_model_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("working_models.id"), nullable=True
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    source_request_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    working_model: Mapped[Optional["WorkingModel"]] = relationship(
        foreign_keys=[working_model_id]
    )


class UserJobEvent(Base, TimestampMixin, TenantMixin):
    """Dated audit log of transfers / promotions / billing changes."""

    __tablename__ = "user_job_events"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    from_value: Mapped[Optional[str]] = mapped_column(Text)
    to_value: Mapped[Optional[str]] = mapped_column(Text)
    source_request_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    created_by: Mapped[Optional[User]] = relationship(foreign_keys=[created_by_id])


class CompensationChangeRequest(Base, TimestampMixin, TenantMixin):
    """Hike / promotion suggestion routed through a 2-level approval chain.

    Stage flow: ``suggested`` -> ``l1_approved`` -> ``l2_approved`` -> ``applied``
    (or ``rejected`` from any pending stage). Level 1 is the Engineering Manager
    over the employee's team; level 2 is the Director.
    """

    __tablename__ = "compensation_change_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    request_type: Mapped[str] = mapped_column(String(32), nullable=False, default="hike")
    stage: Mapped[str] = mapped_column(String(32), nullable=False, default="suggested")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    suggested_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    hike_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))
    currency_code: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    current_monthly_salary: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 2))
    proposed_monthly_salary: Mapped[Optional[Decimal]] = mapped_column(Numeric(14, 2))
    new_role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id"), nullable=True
    )
    new_designation: Mapped[Optional[str]] = mapped_column(String(120))
    new_working_model_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("working_models.id"), nullable=True
    )
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    justification: Mapped[Optional[str]] = mapped_column(Text)
    l1_approver_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    l1_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    l2_approver_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    l2_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    suggested_by: Mapped[Optional[User]] = relationship(foreign_keys=[suggested_by_id])
    new_role: Mapped[Optional[Role]] = relationship(foreign_keys=[new_role_id])
    new_working_model: Mapped[Optional["WorkingModel"]] = relationship(
        foreign_keys=[new_working_model_id]
    )
    l1_approver: Mapped[Optional[User]] = relationship(foreign_keys=[l1_approver_id])
    l2_approver: Mapped[Optional[User]] = relationship(foreign_keys=[l2_approver_id])


class Ticket(Base, TimestampMixin, TenantMixin):
    """Help-desk / service-desk ticket (IT, Facility, Admin, HR, …).

    A company-wide request tracker: any employee raises a ticket, which is
    routed by ``category`` to the responsible team and worked by an assignee
    through a simple status lifecycle. Workflow fields use plain strings (as with
    :class:`CompensationChangeRequest`) validated by the API schemas.
    """

    __tablename__ = "tickets"
    __table_args__ = (
        UniqueConstraint("tenant_id", "ticket_number", name="uq_tickets_tenant_ticket_number"),
        UniqueConstraint("tenant_id", "idempotency_key", name="uq_tickets_tenant_idempotency_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticket_number: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(20), nullable=False, default="it", index=True)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open", index=True)
    requester_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True
    )
    org_department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org_departments.id"), nullable=True
    )
    location: Mapped[Optional[str]] = mapped_column(String(120))
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    resolution: Mapped[Optional[str]] = mapped_column(Text)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    # Classification and provenance (phase107). Legacy rows keep NULLs.
    subcategory: Mapped[Optional[str]] = mapped_column(String(60), index=True)
    source_module: Mapped[Optional[str]] = mapped_column(String(40), index=True)
    source_record_id: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(200))
    affected_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True
    )
    onboarding_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "onboarding_checklist_items.id", use_alter=True, name="fk_tickets_onboarding_item_id"
        ),
        nullable=True,
        index=True,
    )
    related_asset_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id"), nullable=True, index=True
    )
    related_license_pool_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("software_license_pools.id"), nullable=True
    )
    related_stock_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("inventory_items.id"), nullable=True
    )
    assignment_group: Mapped[Optional[str]] = mapped_column(String(40), index=True)
    needs_owner: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    updated_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    work_performed: Mapped[Optional[str]] = mapped_column(Text)
    resolution_category: Mapped[Optional[str]] = mapped_column(String(40))
    closure_reason: Mapped[Optional[str]] = mapped_column(String(60))
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text)
    pending_reason: Mapped[Optional[str]] = mapped_column(Text)
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    first_response_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    sla_due_at: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True)
    escalation_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    escalated_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_activity_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    review_note: Mapped[Optional[str]] = mapped_column(Text)

    requester: Mapped[User] = relationship(foreign_keys=[requester_id])
    assignee: Mapped[Optional[User]] = relationship(foreign_keys=[assignee_id])
    affected_user: Mapped[Optional[User]] = relationship(foreign_keys=[affected_user_id])
    created_by: Mapped[Optional[User]] = relationship(foreign_keys=[created_by_id])
    onboarding_item: Mapped[Optional["OnboardingChecklistItem"]] = relationship(
        foreign_keys=[onboarding_item_id], post_update=True
    )
    comments: Mapped[list["TicketComment"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketComment.created_at",
    )


class TicketComment(Base, TimestampMixin, TenantMixin):
    """A note / reply on a ticket. ``is_internal`` hides agent-only notes."""

    __tablename__ = "ticket_comments"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticket_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    ticket: Mapped[Ticket] = relationship(back_populates="comments")
    author: Mapped[User] = relationship(foreign_keys=[author_id])


class TicketCategoryRoute(Base, TimestampMixin, TenantMixin):
    """Admin-configured default contact / owner for each ticket category.

    When set, new tickets in that category are auto-assigned to the contact and
    that person can manage the category's queue regardless of their role. When
    unset, tickets fall back to the role-based responder queues.
    """

    __tablename__ = "ticket_category_routes"
    __table_args__ = (
        UniqueConstraint("tenant_id", "category", name="uq_ticket_category_routes_tenant_category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    assignee_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    org_department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org_departments.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    backup_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    escalation_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    effective_from: Mapped[Optional[date]] = mapped_column(Date)

    assignee: Mapped[Optional[User]] = relationship(foreign_keys=[assignee_user_id])
    backup: Mapped[Optional[User]] = relationship(foreign_keys=[backup_user_id])
    escalation: Mapped[Optional[User]] = relationship(foreign_keys=[escalation_user_id])


class TicketRoutingRule(Base, TimestampMixin, TenantMixin):
    """Subcategory / source specific owner override on top of the category route."""

    __tablename__ = "ticket_routing_rules"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    category: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    subcategory: Mapped[Optional[str]] = mapped_column(String(60))
    source_module: Mapped[Optional[str]] = mapped_column(String(40))
    primary_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    backup_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    escalation_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    default_priority: Mapped[Optional[str]] = mapped_column(String(16))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    effective_from: Mapped[Optional[date]] = mapped_column(Date)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    primary: Mapped[Optional[User]] = relationship(foreign_keys=[primary_user_id])
    backup: Mapped[Optional[User]] = relationship(foreign_keys=[backup_user_id])
    escalation: Mapped[Optional[User]] = relationship(foreign_keys=[escalation_user_id])


class TicketSlaPolicy(Base, TimestampMixin, TenantMixin):
    """Response / resolution targets per priority (optionally per category)."""

    __tablename__ = "ticket_sla_policies"
    __table_args__ = (
        UniqueConstraint("tenant_id", "category", "priority", name="uq_ticket_sla_policies_scope"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    category: Mapped[str] = mapped_column(String(20), nullable=False, default="*")
    priority: Mapped[str] = mapped_column(String(16), nullable=False)
    response_hours: Mapped[Optional[int]] = mapped_column(Integer)
    resolution_hours: Mapped[Optional[int]] = mapped_column(Integer)
    due_soon_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    escalate_after_hours: Mapped[Optional[int]] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TicketAssignmentHistory(Base, TimestampMixin, TenantMixin):
    """Every owner / group change on a ticket (never deleted)."""

    __tablename__ = "ticket_assignment_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticket_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True
    )
    previous_assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    new_assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    previous_group: Mapped[Optional[str]] = mapped_column(String(40))
    new_group: Mapped[Optional[str]] = mapped_column(String(40))
    changed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    change_type: Mapped[str] = mapped_column(String(30), nullable=False, default="assign")
    reason: Mapped[Optional[str]] = mapped_column(Text)

    previous_assignee: Mapped[Optional[User]] = relationship(foreign_keys=[previous_assignee_id])
    new_assignee: Mapped[Optional[User]] = relationship(foreign_keys=[new_assignee_id])
    changed_by: Mapped[Optional[User]] = relationship(foreign_keys=[changed_by_id])


class TicketNotificationLog(Base, TimestampMixin, TenantMixin):
    """Delivery record per (ticket, event, recipient) — the dedupe key for alerts."""

    __tablename__ = "ticket_notification_log"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "ticket_id", "event_key", "user_id", name="uq_ticket_notification_log_event"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    ticket_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True
    )
    event_key: Mapped[str] = mapped_column(String(120), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="sent")
    error: Mapped[Optional[str]] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class OnboardingChecklistTemplate(Base, TimestampMixin, TenantMixin):
    """Master onboarding form (e.g. PP-HRD-FO-14). Structure is JSON sections/items."""

    __tablename__ = "onboarding_checklist_templates"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_onboarding_checklist_templates_tenant_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    structure_json: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class OnboardingChecklist(Base, TimestampMixin, TenantMixin):
    """A new-hire onboarding checklist instance (one per joining employee)."""

    __tablename__ = "onboarding_checklists"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("onboarding_checklist_templates.id"), nullable=True
    )
    employee_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True
    )
    employee_name: Mapped[str] = mapped_column(String(200), nullable=False)
    employee_code: Mapped[Optional[str]] = mapped_column(String(40))
    joining_date: Mapped[Optional[date]] = mapped_column(Date)
    designation: Mapped[Optional[str]] = mapped_column(String(120))
    department_name: Mapped[Optional[str]] = mapped_column(String(120))
    org_department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org_departments.id"), nullable=True
    )
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True
    )
    team_name: Mapped[Optional[str]] = mapped_column(String(120))
    role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id"), nullable=True
    )
    role_name: Mapped[Optional[str]] = mapped_column(String(120))
    reporting_manager_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    reporting_manager_name: Mapped[Optional[str]] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress", index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    published_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    template: Mapped[Optional[OnboardingChecklistTemplate]] = relationship()
    employee: Mapped[Optional[User]] = relationship(foreign_keys=[employee_user_id])
    reporting_manager: Mapped[Optional[User]] = relationship(
        foreign_keys=[reporting_manager_id]
    )
    created_by: Mapped[Optional[User]] = relationship(foreign_keys=[created_by_id])
    published_by: Mapped[Optional[User]] = relationship(foreign_keys=[published_by_id])
    org_department: Mapped[Optional["OrgDepartment"]] = relationship(
        foreign_keys=[org_department_id]
    )
    team: Mapped[Optional["Team"]] = relationship(foreign_keys=[team_id])
    role: Mapped[Optional["Role"]] = relationship(foreign_keys=[role_id])
    items: Mapped[list["OnboardingChecklistItem"]] = relationship(
        back_populates="checklist",
        cascade="all, delete-orphan",
        order_by="OnboardingChecklistItem.sort_order",
    )


class OnboardingChecklistItem(Base, TimestampMixin, TenantMixin):
    """One checklist line item with owner responsibility and completion status."""

    __tablename__ = "onboarding_checklist_items"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    checklist_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("onboarding_checklists.id"), nullable=False, index=True
    )
    section: Mapped[str] = mapped_column(String(80), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    item_text: Mapped[str] = mapped_column(String(500), nullable=False)
    responsibility: Mapped[str] = mapped_column(String(40), nullable=False, default="hr")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="not_started")
    owner_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True
    )
    help_ticket_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tickets.id"), nullable=True, index=True
    )
    completed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    completion_date: Mapped[Optional[date]] = mapped_column(Date)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    requires_request: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    validation_rule: Mapped[Optional[str]] = mapped_column(String(40))
    status_reason: Mapped[Optional[str]] = mapped_column(Text)
    status_changed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    status_changed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completion_type: Mapped[Optional[str]] = mapped_column(String(30))
    # Execution configuration copied from the template item (phase107).
    execution_type: Mapped[Optional[str]] = mapped_column(String(30))
    mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    blocks_completion: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    evidence_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reversible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    task_priority: Mapped[Optional[str]] = mapped_column(String(16))
    ticket_category: Mapped[Optional[str]] = mapped_column(String(20))
    ticket_subcategory: Mapped[Optional[str]] = mapped_column(String(60))
    completion_rule: Mapped[Optional[str]] = mapped_column(String(20))
    owner_role: Mapped[Optional[str]] = mapped_column(String(80))
    confirm_by: Mapped[Optional[str]] = mapped_column(String(20))
    evidence_note: Mapped[Optional[str]] = mapped_column(Text)

    checklist: Mapped[OnboardingChecklist] = relationship(back_populates="items")
    owner: Mapped[Optional[User]] = relationship(foreign_keys=[owner_user_id])
    help_ticket: Mapped[Optional["Ticket"]] = relationship(foreign_keys=[help_ticket_id])
    completed_by: Mapped[Optional[User]] = relationship(foreign_keys=[completed_by_id])
    status_changed_by: Mapped[Optional[User]] = relationship(foreign_keys=[status_changed_by_id])


class ExitInterview(Base, TimestampMixin, TenantMixin):
    """Generic employee exit interview (PP-HRD-FO-30) — one per departing employee."""

    __tablename__ = "exit_interviews"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    form_code: Mapped[str] = mapped_column(String(40), nullable=False, default="PP-HRD-FO-30")
    employee_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True
    )
    employee_name: Mapped[str] = mapped_column(String(200), nullable=False)
    employee_code: Mapped[Optional[str]] = mapped_column(String(40))
    designation: Mapped[Optional[str]] = mapped_column(String(120))
    department_name: Mapped[Optional[str]] = mapped_column(String(120))
    org_department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org_departments.id"), nullable=True
    )
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id"), nullable=True
    )
    team_name: Mapped[Optional[str]] = mapped_column(String(120))
    role_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id"), nullable=True
    )
    role_name: Mapped[Optional[str]] = mapped_column(String(120))
    reporting_manager_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    reporting_manager_name: Mapped[Optional[str]] = mapped_column(String(200))
    last_working_date: Mapped[Optional[date]] = mapped_column(Date)
    resignation_date: Mapped[Optional[date]] = mapped_column(Date)
    interview_date: Mapped[Optional[date]] = mapped_column(Date)
    interviewer_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    interviewer_name: Mapped[Optional[str]] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft", index=True
    )
    # JSON map of question_id -> answer (string / number / choice).
    answers_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    notes: Mapped[Optional[str]] = mapped_column(Text)
    attitude_was_good: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    skillset_rating: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    eligible_for_rehire: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    published_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    employee: Mapped[Optional[User]] = relationship(foreign_keys=[employee_user_id])
    reporting_manager: Mapped[Optional[User]] = relationship(
        foreign_keys=[reporting_manager_id]
    )
    interviewer: Mapped[Optional[User]] = relationship(foreign_keys=[interviewer_user_id])
    created_by: Mapped[Optional[User]] = relationship(foreign_keys=[created_by_id])
    published_by: Mapped[Optional[User]] = relationship(foreign_keys=[published_by_id])
    org_department: Mapped[Optional["OrgDepartment"]] = relationship(
        foreign_keys=[org_department_id]
    )
    team: Mapped[Optional["Team"]] = relationship(foreign_keys=[team_id])
    role: Mapped[Optional["Role"]] = relationship(foreign_keys=[role_id])


class BackgroundJob(Base, TimestampMixin, TenantMixin):
    """Durable background work queue (R1 platform)."""

    __tablename__ = "background_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="queued", index=True
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    run_after: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[Optional[str]] = mapped_column(Text)


# Phase 7 foundation models (registers tables with metadata)
from app.models.foundation import (  # noqa: E402, F401
    CompanySettings,
    ContactType,
    Department,
    EngineeringDiscipline,
    FilePathSettings,
    Holiday,
    EmailSettings,
    EmailTemplate,
    EmailMessage,
    NotificationSettings,
    Skill,
    UserPreferences,
    UserSkill,
)
from app.models.intelligence import (  # noqa: E402, F401
    EngineeringChange,
    LessonLearned,
    ProjectDecision,
    ProjectKnowledgeRecord,
)
from app.models.control_tower import (  # noqa: E402, F401
    ProjectRiskEvaluationRun,
    ProjectRiskFinding,
    ProjectRiskFindingEvent,
)
from app.models.enterprise import (  # noqa: E402, F401
    DocumentAsset,
    LearningPlan,
    LearningPlanItem,
    LegalEntity,
)
from app.models.training import (  # noqa: E402, F401
    TrainingAssignment,
    TrainingCourse,
)
from app.models.skills import (  # noqa: E402, F401
    ProjectSkillRequirement,
    SkillDevelopmentPlan,
    SkillProficiencyLevel,
    SkillRelationship,
    UserSkillEvent,
    UserSkillEvidence,
)
from app.models.workflow import (  # noqa: E402, F401
    AutomationExecution,
    AutomationRule,
    ProjectTemplateReconciliation,
)
from app.models.assistant import (  # noqa: E402, F401
    AIConversation,
    AIMessage,
    AIRecommendation,
    AIToolExecution,
)
from app.models.prediction import (  # noqa: E402, F401
    Prediction,
    PredictionModelVersion,
    PredictionRun,
    PredictionScenario,
    PredictionSetting,
)
from app.models.commercial import (  # noqa: E402, F401
    FeatureFlag,
    Tenant,
)
from app.models.integrations import (  # noqa: E402, F401
    ApiKey,
    WebhookDelivery,
    WebhookEndpoint,
)
from app.models.commercial_readiness import (  # noqa: E402, F401
    CommercialSignoff,
    DesignPartner,
    TrustControlCheck,
)
from app.models.workstream import (  # noqa: E402, F401
    ProjectSavedView,
    ProjectWorkstream,
    Workstream,
)
from app.models.it_operations import (  # noqa: E402, F401
    Asset,
    AssetAssignment,
    AssetCustomerReturn,
    AssetType,
    Computer,
    EmployeeSoftwareRequirement,
    InventoryItem,
    IPAddress,
    IPAssignmentHistory,
    ITSettings,
    ITSupplier,
    ITUserAccount,
    Network,
    ResourcePackage,
    ResourcePackageHardwareLine,
    ResourcePackageSoftwareLine,
    SoftwareAssignment,
    SoftwareCatalog,
    SoftwareLicensePool,
)
from app.models.sales import (  # noqa: E402, F401
    CustomerSalesProfile,
    SalesAccountType,
    SalesPriority,
    SalesRelationshipStatus,
)
