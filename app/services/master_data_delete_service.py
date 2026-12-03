"""Dependency checks and safe permanent deletion for master data records."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.core.system_roles import SYSTEM_ROLE_NAMES
from app.models.enums import ActivityAction, EntityType
from app.models.finance import Quote
from app.models.sales import (
    CustomerSalesProfile,
    SalesAccountActivity,
    SalesAccountNote,
    SalesBulkOperationItem,
    SalesContact,
    SalesContactNote,
)
from app.models.models import (
    Contact,
    Customer,
    NonProductiveCode,
    Project,
    ProjectTemplate,
    ProjectType,
    Role,
    Stream,
    TaskType,
    Team,
    TimesheetEntry,
    User,
    WorkingModel,
)
from app.schemas.delete_check import DeleteCheckResponse
from app.services.activity_service import log_activity

DELETE_ENTITY_TYPES: dict[str, EntityType] = {
    "customer": EntityType.customer,
    "contact": EntityType.contact,
    "team": EntityType.team,
    "role": EntityType.role,
    "stream": EntityType.stream,
    "task_type": EntityType.task_type,
    "project_template": EntityType.project_template,
    "project_type": EntityType.project_type,
    "working_model": EntityType.working_model,
    "np_code": EntityType.np_code,
}


@dataclass(frozen=True)
class _CheckResult:
    record_name: str
    record_type: str
    blockers: list[str]

    @property
    def related_records(self) -> list[str]:
        return list(self.blockers)

    def to_response(self) -> DeleteCheckResponse:
        return DeleteCheckResponse(
            can_delete=not self.blockers,
            blockers=self.blockers,
            record_name=self.record_name,
            record_type=self.record_type,
            related_records=self.related_records,
        )


def _count(query) -> int:
    return int(query or 0)


def check_customer_delete(db: Session, customer_id: UUID) -> DeleteCheckResponse:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ProTrackValidationError("Customer not found")
    blockers: list[str] = []
    projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.customer_id == customer_id, Project.is_deleted.is_(False))
        )
    )
    if projects:
        blockers.append(f"{projects} active project{'s' if projects != 1 else ''}")
    contacts = _count(
        db.scalar(select(func.count()).select_from(Contact).where(Contact.customer_id == customer_id))
    )
    if contacts:
        blockers.append(f"{contacts} contact{'s' if contacts != 1 else ''}")
    templates = _count(
        db.scalar(
            select(func.count())
            .select_from(ProjectTemplate)
            .where(ProjectTemplate.customer_id == customer_id)
        )
    )
    if templates:
        blockers.append(f"{templates} project template{'s' if templates != 1 else ''}")
    entries = _count(
        db.scalar(
            select(func.count())
            .select_from(TimesheetEntry)
            .where(TimesheetEntry.customer_id == customer_id)
        )
    )
    if entries:
        blockers.append(f"{entries} timesheet entr{'y' if entries == 1 else 'ies'}")
    end_customer_projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.end_customer_id == customer_id, Project.is_deleted.is_(False))
        )
    )
    if end_customer_projects:
        blockers.append(
            f"{end_customer_projects} project{'s' if end_customer_projects != 1 else ''} where this is the end customer"
        )
    children = _count(
        db.scalar(
            select(func.count()).select_from(Customer).where(Customer.parent_customer_id == customer_id)
        )
    )
    if children:
        blockers.append(f"{children} child customer record{'s' if children != 1 else ''}")
    profiles = _count(
        db.scalar(
            select(func.count())
            .select_from(CustomerSalesProfile)
            .where(CustomerSalesProfile.customer_id == customer_id)
        )
    )
    if profiles:
        blockers.append(f"{profiles} sales profile — archive this customer instead of deleting it")
    sales_contacts = _count(
        db.scalar(
            select(func.count()).select_from(SalesContact).where(SalesContact.customer_id == customer_id)
        )
    )
    if sales_contacts:
        blockers.append(f"{sales_contacts} sales contact{'s' if sales_contacts != 1 else ''}")
    activities = _count(
        db.scalar(
            select(func.count())
            .select_from(SalesAccountActivity)
            .where(SalesAccountActivity.customer_id == customer_id)
        )
    )
    if activities:
        blockers.append(f"{activities} sales activit{'y' if activities == 1 else 'ies'}")
    notes = _count(
        db.scalar(
            select(func.count()).select_from(SalesAccountNote).where(SalesAccountNote.customer_id == customer_id)
        )
    )
    if notes:
        blockers.append(f"{notes} sales note{'s' if notes != 1 else ''}")
    contact_notes = _count(
        db.scalar(
            select(func.count()).select_from(SalesContactNote).where(SalesContactNote.customer_id == customer_id)
        )
    )
    if contact_notes:
        blockers.append(f"{contact_notes} sales contact note{'s' if contact_notes != 1 else ''}")
    bulk_items = _count(
        db.scalar(
            select(func.count())
            .select_from(SalesBulkOperationItem)
            .where(SalesBulkOperationItem.customer_id == customer_id)
        )
    )
    if bulk_items:
        blockers.append(f"{bulk_items} sales bulk-change record{'s' if bulk_items != 1 else ''}")
    quotes = _count(
        db.scalar(select(func.count()).select_from(Quote).where(Quote.customer_id == customer_id))
    )
    if quotes:
        blockers.append(
            f"{quotes} finance quote{'s' if quotes != 1 else ''}, including any invoices and payments on them"
        )
    if blockers:
        blockers.append("Archive keeps the customer and its history. Delete is only for a customer with no linked records.")
    return _CheckResult(customer.name, "Customer", blockers).to_response()


def check_contact_delete(db: Session, contact_id: UUID) -> DeleteCheckResponse:
    contact = db.get(Contact, contact_id)
    if contact is None:
        raise ProTrackValidationError("Contact not found")
    blockers: list[str] = []
    projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.customer_contact_id == contact_id, Project.is_deleted.is_(False))
        )
    )
    if projects:
        blockers.append(f"{projects} project{'s' if projects != 1 else ''}")
    name = f"{contact.first_name} {contact.last_name}".strip()
    return _CheckResult(name, "Contact", blockers).to_response()


def check_team_delete(db: Session, team_id: UUID) -> DeleteCheckResponse:
    team = db.get(Team, team_id)
    if team is None:
        raise ProTrackValidationError("Team not found")
    blockers: list[str] = []
    users = _count(
        db.scalar(select(func.count()).select_from(User).where(User.team_id == team_id, User.is_deleted.is_(False)))
    )
    if users:
        blockers.append(f"{users} assigned user{'s' if users != 1 else ''}")
    projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.team_id == team_id, Project.is_deleted.is_(False))
        )
    )
    if projects:
        blockers.append(f"{projects} project{'s' if projects != 1 else ''}")
    default_customers = _count(
        db.scalar(
            select(func.count())
            .select_from(Customer)
            .where(Customer.default_team_id == team_id)
        )
    )
    if default_customers:
        blockers.append(f"{default_customers} customer default team reference{'s' if default_customers != 1 else ''}")
    default_templates = _count(
        db.scalar(
            select(func.count())
            .select_from(ProjectTemplate)
            .where(ProjectTemplate.default_team_id == team_id)
        )
    )
    if default_templates:
        blockers.append(f"{default_templates} template default team reference{'s' if default_templates != 1 else ''}")
    return _CheckResult(team.name, "Team", blockers).to_response()


def check_role_delete(db: Session, role_id: UUID) -> DeleteCheckResponse:
    role = db.get(Role, role_id)
    if role is None:
        raise ProTrackValidationError("Role not found")
    blockers: list[str] = []
    if role.name in SYSTEM_ROLE_NAMES:
        blockers.append("system role cannot be deleted")
    users = _count(
        db.scalar(select(func.count()).select_from(User).where(User.role_id == role_id, User.is_deleted.is_(False)))
    )
    if users:
        blockers.append(f"{users} assigned user{'s' if users != 1 else ''}")
    return _CheckResult(role.name, "Role", blockers).to_response()


def check_stream_delete(db: Session, stream_id: UUID) -> DeleteCheckResponse:
    stream = db.get(Stream, stream_id)
    if stream is None:
        raise ProTrackValidationError("Stream not found")
    blockers: list[str] = []
    task_types = _count(
        db.scalar(select(func.count()).select_from(TaskType).where(TaskType.stream_id == stream_id))
    )
    if task_types:
        blockers.append(f"{task_types} task type{'s' if task_types != 1 else ''}")
    projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.stream_id == stream_id, Project.is_deleted.is_(False))
        )
    )
    if projects:
        blockers.append(f"{projects} project{'s' if projects != 1 else ''}")
    return _CheckResult(stream.name, "Stream", blockers).to_response()


def check_task_type_delete(db: Session, task_type_id: UUID) -> DeleteCheckResponse:
    task_type = db.get(TaskType, task_type_id)
    if task_type is None:
        raise ProTrackValidationError("Task type not found")
    blockers: list[str] = []
    entries = _count(
        db.scalar(
            select(func.count())
            .select_from(TimesheetEntry)
            .where(TimesheetEntry.task_type_id == task_type_id)
        )
    )
    if entries:
        blockers.append(f"{entries} timesheet entr{'y' if entries == 1 else 'ies'}")
    return _CheckResult(task_type.name, "Task Type", blockers).to_response()


def check_project_template_delete(db: Session, template_id: UUID) -> DeleteCheckResponse:
    template = db.get(ProjectTemplate, template_id)
    if template is None:
        raise ProTrackValidationError("Project template not found")
    blockers: list[str] = []
    projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.project_template_id == template_id, Project.is_deleted.is_(False))
        )
    )
    if projects:
        blockers.append(f"{projects} project{'s' if projects != 1 else ''}")
    default_customers = _count(
        db.scalar(
            select(func.count())
            .select_from(Customer)
            .where(Customer.default_project_template_id == template_id)
        )
    )
    if default_customers:
        blockers.append(
            f"{default_customers} customer default template reference{'s' if default_customers != 1 else ''}"
        )
    return _CheckResult(template.name, "Project Template", blockers).to_response()


def check_project_type_delete(db: Session, project_type_id: UUID) -> DeleteCheckResponse:
    project_type = db.get(ProjectType, project_type_id)
    if project_type is None:
        raise ProTrackValidationError("Project type not found")
    blockers: list[str] = []
    projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.project_type_id == project_type_id, Project.is_deleted.is_(False))
        )
    )
    if projects:
        blockers.append(f"{projects} project{'s' if projects != 1 else ''}")
    templates = _count(
        db.scalar(
            select(func.count())
            .select_from(ProjectTemplate)
            .where(ProjectTemplate.project_type_id == project_type_id)
        )
    )
    if templates:
        blockers.append(f"{templates} template{'s' if templates != 1 else ''}")
    default_customers = _count(
        db.scalar(
            select(func.count())
            .select_from(Customer)
            .where(Customer.default_project_type_id == project_type_id)
        )
    )
    if default_customers:
        blockers.append(
            f"{default_customers} customer default type reference{'s' if default_customers != 1 else ''}"
        )
    return _CheckResult(project_type.name, "Project Type", blockers).to_response()


def check_np_code_delete(db: Session, code_id: UUID) -> DeleteCheckResponse:
    code = db.get(NonProductiveCode, code_id)
    if code is None:
        raise ProTrackValidationError("NP code not found")
    blockers: list[str] = []
    entries = _count(
        db.scalar(
            select(func.count())
            .select_from(TimesheetEntry)
            .where(TimesheetEntry.non_productive_code_id == code_id)
        )
    )
    if entries:
        blockers.append(f"{entries} timesheet entr{'y' if entries == 1 else 'ies'}")
    return _CheckResult(code.name, "Non Productive Code", blockers).to_response()


def check_working_model_delete(db: Session, model_id: UUID) -> DeleteCheckResponse:
    model = db.get(WorkingModel, model_id)
    if model is None:
        raise ProTrackValidationError("Working model not found")
    blockers: list[str] = []
    projects = _count(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.working_model_id == model_id, Project.is_deleted.is_(False))
        )
    )
    if projects:
        blockers.append(f"{projects} active project{'s' if projects != 1 else ''}")
    customers = _count(
        db.scalar(
            select(func.count())
            .select_from(Customer)
            .where(Customer.default_working_model_id == model_id)
        )
    )
    if customers:
        blockers.append(
            f"{customers} customer default reference{'s' if customers != 1 else ''}"
        )
    users = _count(
        db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.default_working_model_id == model_id)
        )
    )
    if users:
        blockers.append(f"{users} user default reference{'s' if users != 1 else ''}")
    return _CheckResult(model.name, "Working Model", blockers).to_response()


DELETE_CHECKERS = {
    "customer": check_customer_delete,
    "contact": check_contact_delete,
    "team": check_team_delete,
    "role": check_role_delete,
    "stream": check_stream_delete,
    "task_type": check_task_type_delete,
    "project_template": check_project_template_delete,
    "project_type": check_project_type_delete,
    "working_model": check_working_model_delete,
    "np_code": check_np_code_delete,
}


def run_delete_check(db: Session, entity_key: str, record_id: UUID) -> DeleteCheckResponse:
    checker = DELETE_CHECKERS.get(entity_key)
    if checker is None:
        raise ProTrackValidationError(f"No delete check configured for {entity_key}")
    return checker(db, record_id)


def ensure_can_delete(db: Session, entity_key: str, record_id: UUID) -> DeleteCheckResponse:
    result = run_delete_check(db, entity_key, record_id)
    if not result.can_delete:
        detail = ", ".join(result.blockers) or "Record is currently in use"
        raise ProTrackValidationError(f"This record is currently in use: {detail}")
    return result


def log_record_deleted(
    db: Session,
    *,
    user: User,
    entity_key: str,
    record_id: UUID,
    record_name: str,
) -> None:
    entity_type = DELETE_ENTITY_TYPES.get(entity_key)
    if entity_type is None:
        return
    log_activity(
        db,
        user=user,
        entity_type=entity_type,
        entity_id=record_id,
        action=ActivityAction.record_deleted,
        new_value=record_name,
    )
