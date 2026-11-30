from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import DueDateCalculationMode, NonProductiveCodeCategory, TaskTypeFunctionCategory, WorkingModelCode
from app.schemas.common import BlankOptionalFieldsMixin, TimestampSchema


class StreamBase(BaseModel):
    name: str = Field(max_length=100)
    description: str | None = None
    is_active: bool = True
    allow_post_completion_timesheet: bool = True
    use_project_prefix: bool = False
    use_project_numbering: bool = False
    project_number_prefix: str | None = Field(default=None, max_length=50)
    project_number_format: str | None = Field(default=None, max_length=100)
    next_project_sequence: int = Field(default=1, ge=1)


class StreamCreate(BlankOptionalFieldsMixin, StreamBase):
    pass


class StreamUpdate(BlankOptionalFieldsMixin, BaseModel):
    name: str | None = Field(default=None, max_length=100)
    description: str | None = None
    is_active: bool | None = None
    allow_post_completion_timesheet: bool | None = None
    use_project_prefix: bool | None = None
    use_project_numbering: bool | None = None
    project_number_prefix: str | None = Field(default=None, max_length=50)
    project_number_format: str | None = Field(default=None, max_length=100)
    next_project_sequence: int | None = Field(default=None, ge=1)


class StreamRead(StreamBase, TimestampSchema):
    pass


class WorkingModelBase(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    strategy_key: WorkingModelCode
    name: str = Field(max_length=120)
    description: str | None = None
    sort_order: int = 0
    is_active: bool = True
    is_archived: bool = False


class WorkingModelCreate(BlankOptionalFieldsMixin, WorkingModelBase):
    pass


class WorkingModelUpdate(BlankOptionalFieldsMixin, BaseModel):
    code: str | None = Field(default=None, max_length=50)
    strategy_key: WorkingModelCode | None = None
    name: str | None = Field(default=None, max_length=120)
    description: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None
    is_archived: bool | None = None


class WorkingModelRead(WorkingModelBase, TimestampSchema):
    pass


class WorkingModelReorderRequest(BaseModel):
    ordered_ids: list[UUID] = Field(min_length=1)


class CustomerBase(BaseModel):
    name: str = Field(max_length=200)
    code: str | None = Field(default=None, max_length=20)
    address: str | None = None
    notes: str | None = None
    is_active: bool = True
    default_project_template_id: UUID | None = None
    default_team_id: UUID | None = None
    default_project_type_id: UUID | None = None
    default_working_model_id: UUID | None = None
    default_folder_structure: str | None = Field(default=None, max_length=500)
    due_date_calculation: DueDateCalculationMode = DueDateCalculationMode.from_start
    project_number_format: str | None = Field(default=None, max_length=100)
    project_number_prefix: str | None = Field(default=None, max_length=50)
    default_currency_code: str = Field(default="INR", min_length=3, max_length=3)
    default_payment_terms: str | None = Field(default=None, max_length=100)
    default_payment_terms_days: int | None = Field(default=None, ge=0, le=365)
    default_payment_model: str | None = Field(default=None, max_length=40)
    default_payment_terms_description: str | None = Field(default=None, max_length=500)
    country: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    website: str | None = Field(default=None, max_length=255)
    tax_registration_number: str | None = Field(default=None, max_length=100)


class CustomerCreate(BlankOptionalFieldsMixin, CustomerBase):
    pass


class CustomerUpdate(BlankOptionalFieldsMixin, BaseModel):
    name: str | None = Field(default=None, max_length=200)
    code: str | None = Field(default=None, max_length=20)
    address: str | None = None
    notes: str | None = None
    is_active: bool | None = None
    default_project_template_id: UUID | None = None
    default_team_id: UUID | None = None
    default_project_type_id: UUID | None = None
    default_working_model_id: UUID | None = None
    default_folder_structure: str | None = Field(default=None, max_length=500)
    due_date_calculation: DueDateCalculationMode | None = None
    project_number_format: str | None = Field(default=None, max_length=100)
    project_number_prefix: str | None = Field(default=None, max_length=50)
    default_currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    default_payment_terms: str | None = Field(default=None, max_length=100)
    default_payment_terms_days: int | None = Field(default=None, ge=0, le=365)
    default_payment_model: str | None = Field(default=None, max_length=40)
    default_payment_terms_description: str | None = Field(default=None, max_length=500)
    country: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    website: str | None = Field(default=None, max_length=255)
    tax_registration_number: str | None = Field(default=None, max_length=100)


class CustomerRead(CustomerBase, TimestampSchema):
    parent_customer_id: UUID | None = None


class PaymentMilestoneBase(BaseModel):
    sequence: int = Field(default=1, ge=1)
    name: str = Field(max_length=200)
    percentage: float | None = Field(default=None, ge=0, le=100)
    fixed_amount: float | None = Field(default=None, ge=0)
    trigger_type: str = Field(default="CUSTOM_EVENT", max_length=60)
    trigger_description: str | None = Field(default=None, max_length=500)
    invoice_timing: str = Field(default="ON_TRIGGER", max_length=40)
    payment_timing: str = Field(default="NET_DAYS", max_length=40)
    payment_terms_days: int | None = Field(default=None, ge=0, le=365)
    due_date_rule: str | None = Field(default=None, max_length=200)
    is_active: bool = True


class CustomerPaymentMilestoneCreate(PaymentMilestoneBase):
    pass


class CustomerPaymentMilestoneRead(PaymentMilestoneBase, TimestampSchema):
    id: UUID
    customer_id: UUID


class CustomerPaymentMilestonesReplace(BaseModel):
    milestones: list[CustomerPaymentMilestoneCreate] = Field(default_factory=list)
    reason: str | None = None


class QuotePaymentMilestoneCreate(PaymentMilestoneBase):
    pass


class QuotePaymentMilestoneRead(PaymentMilestoneBase, TimestampSchema):
    id: UUID
    quote_id: UUID
    trigger_status: str = "NOT_YET_TRIGGERED"
    triggered_at: datetime | None = None
    triggered_by_id: UUID | None = None
    fulfilled_invoice_line_id: UUID | None = None


class QuotePaymentScheduleReplace(BaseModel):
    payment_model: str | None = Field(default=None, max_length=40)
    payment_terms: str | None = Field(default=None, max_length=100)
    payment_terms_days: int | None = Field(default=None, ge=0, le=365)
    milestones: list[QuotePaymentMilestoneCreate] = Field(default_factory=list)
    reason: str | None = None


class ContactBase(BaseModel):
    customer_id: UUID
    first_name: str = Field(max_length=100)
    last_name: str = Field(max_length=100)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    job_title: str | None = Field(default=None, max_length=100)
    contact_type_id: UUID | None = None
    is_primary: bool = False
    is_active: bool = True


class ContactCreate(BlankOptionalFieldsMixin, ContactBase):
    pass


class ContactUpdate(BlankOptionalFieldsMixin, BaseModel):
    customer_id: UUID | None = None
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    job_title: str | None = Field(default=None, max_length=100)
    contact_type_id: UUID | None = None
    is_primary: bool | None = None
    is_active: bool | None = None


class ContactRead(ContactBase, TimestampSchema):
    pass


class TaskTypeBase(BaseModel):
    stream_id: UUID
    name: str = Field(max_length=100)
    description: str | None = None
    is_billable: bool = True
    is_active: bool = True
    function_category: TaskTypeFunctionCategory = TaskTypeFunctionCategory.engineering


class TaskTypeCreate(BlankOptionalFieldsMixin, TaskTypeBase):
    pass


class TaskTypeUpdate(BlankOptionalFieldsMixin, BaseModel):
    stream_id: UUID | None = None
    name: str | None = Field(default=None, max_length=100)
    description: str | None = None
    is_billable: bool | None = None
    is_active: bool | None = None
    function_category: TaskTypeFunctionCategory | None = None


class TaskTypeRead(TaskTypeBase, TimestampSchema):
    pass


class NonProductiveCodeBase(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    description: str | None = Field(default=None, max_length=255)
    category: NonProductiveCodeCategory = NonProductiveCodeCategory.non_productive
    is_active: bool = True
    is_archived: bool = False
    sort_order: int = 0


class NonProductiveCodeCreate(BlankOptionalFieldsMixin, NonProductiveCodeBase):
    pass


class NonProductiveCodeUpdate(BlankOptionalFieldsMixin, BaseModel):
    code: str | None = Field(default=None, max_length=20)
    description: str | None = Field(default=None, max_length=255)
    category: NonProductiveCodeCategory | None = None
    is_active: bool | None = None
    is_archived: bool | None = None
    sort_order: int | None = None


class NonProductiveCodeRead(NonProductiveCodeBase, TimestampSchema):
    pass
