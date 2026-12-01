from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user, require_roles
from app.api.deps import get_db
from app.core.config import COMPANY_LOGO_DIR
from app.core.uploads import enforce_upload_size
from app.crud.foundation import (
    department,
    get_or_create_branding_settings,
    get_or_create_company_settings,
    get_or_create_email_settings,
    get_or_create_file_path_settings,
    get_or_create_notification_settings,
    holiday,
    list_contact_types,
    list_disciplines,
    list_email_templates,
    list_skills,
    list_user_skills,
    restore_default_branding_settings,
    update_branding_settings,
    update_company_settings,
    update_email_settings,
    update_email_template,
    update_file_path_settings,
    update_notification_settings,
)
from app.schemas.settings import (
    BrandingSettingsRead,
    BrandingSettingsUpdate,
    CompanySettingsRead,
    CompanySettingsUpdate,
    ContactTypeRead,
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    EmailSettingsRead,
    EmailSettingsUpdate,
    EmailTemplateRead,
    EmailTemplateUpdate,
    EmailTestRequest,
    EngineeringDisciplineRead,
    FilePathSettingsRead,
    FilePathSettingsUpdate,
    HolidayCreate,
    HolidayRead,
    HolidayUpdate,
    NotificationSettingsRead,
    NotificationSettingsUpdate,
    PublicBrandingRead,
    PublicCompanySettingsRead,
    PublicSettingsRead,
    SkillRead,
    TimesheetPolicySettingsRead,
    UserSkillCreate,
    UserSkillRead,
)
from app.schemas.enterprise import LegalEntityCreate, LegalEntityRead
from app.models.models import User
from app.models.skills import STATUS_ARCHIVED
from app.services.skills.access import resolve_skill_access
from app.services.skills.errors import SkillError
from app.services.skills.profiles import legacy_replace

router = APIRouter(prefix="/settings", tags=["settings"])
admin_access = [Depends(require_roles("Admin"))]

# SVG is intentionally excluded: SVGs can carry embedded scripts and would be a
# stored-XSS vector when served inline.
ALLOWED_LOGO_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
}


@router.get("/public", response_model=PublicSettingsRead)
def get_public_settings(db: Session = Depends(get_db)):
    from app.db.tenant_filter import use_tenant
    from app.models.commercial import PROSOHM_TENANT_ID

    # This route has no signed-in user. Request logging clears inherited tenant
    # context, so the company row is read as the deployment tenant. The filter
    # stays on; a client still cannot choose another tenant.
    with use_tenant(PROSOHM_TENANT_ID):
        company = get_or_create_company_settings(db)
        branding = get_or_create_branding_settings(db)
        return PublicSettingsRead(
            company=PublicCompanySettingsRead(
                company_name=company.company_name,
                company_short_name=company.company_short_name,
                logo_url=company.logo_url,
                website=company.website,
                financial_year_start_month=company.financial_year_start_month or 4,
            ),
            branding=PublicBrandingRead.model_validate(branding, from_attributes=True),
        )


@router.get("/company", response_model=CompanySettingsRead)
def get_company_settings(db: Session = Depends(get_db)):
    return get_or_create_company_settings(db)


_LOGO_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


@router.get("/company/logo")
def get_company_logo(db: Session = Depends(get_db)):
    """Serve the company logo through the API path.

    Serving via /api (rather than only the /uploads static mount) guarantees the
    logo is reachable in every deployment, including behind IIS reverse proxies
    that only forward /api to the backend. Cached so it loads reliably.
    """
    company = get_or_create_company_settings(db)
    candidates = []
    if company.logo_url:
        candidates.append(COMPANY_LOGO_DIR / company.logo_url.rsplit("/", 1)[-1])
    candidates.extend(sorted(COMPANY_LOGO_DIR.glob("company-logo.*")))

    for path in candidates:
        if path.is_file():
            media_type = _LOGO_MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")
            return FileResponse(
                path,
                media_type=media_type,
                headers={"Cache-Control": "public, max-age=3600"},
            )
    return Response(status_code=status.HTTP_404_NOT_FOUND)


@router.patch("/company", response_model=CompanySettingsRead, dependencies=admin_access)
def patch_company_settings(payload: CompanySettingsUpdate, db: Session = Depends(get_db)):
    return update_company_settings(db, payload)


@router.post("/company/logo", response_model=CompanySettingsRead, dependencies=admin_access)
async def upload_company_logo(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content_type = file.content_type or ""
    if content_type not in ALLOWED_LOGO_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Logo must be PNG or JPG.",
        )
    extension = ALLOWED_LOGO_TYPES[content_type]
    COMPANY_LOGO_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"company-logo{extension}"
    destination = COMPANY_LOGO_DIR / filename
    data = await file.read()
    enforce_upload_size(data, max_bytes=2 * 1024 * 1024)
    destination.write_bytes(data)
    return update_company_settings(
        db,
        CompanySettingsUpdate(logo_url=f"/uploads/company/{filename}"),
    )


@router.get("/branding", response_model=BrandingSettingsRead)
def get_branding_settings(db: Session = Depends(get_db)):
    return get_or_create_branding_settings(db)


@router.patch("/branding", response_model=BrandingSettingsRead, dependencies=admin_access)
def patch_branding_settings(payload: BrandingSettingsUpdate, db: Session = Depends(get_db)):
    return update_branding_settings(db, payload)


@router.post(
    "/branding/restore-defaults",
    response_model=BrandingSettingsRead,
    dependencies=admin_access,
)
def restore_branding_defaults(db: Session = Depends(get_db)):
    return restore_default_branding_settings(db)


@router.get("/file-paths", response_model=FilePathSettingsRead)
def get_file_path_settings(db: Session = Depends(get_db)):
    return get_or_create_file_path_settings(db)


@router.patch("/file-paths", response_model=FilePathSettingsRead, dependencies=admin_access)
def patch_file_path_settings(payload: FilePathSettingsUpdate, db: Session = Depends(get_db)):
    return update_file_path_settings(db, payload)


@router.get("/notifications", response_model=NotificationSettingsRead)
def get_notification_settings(db: Session = Depends(get_db)):
    return get_or_create_notification_settings(db)


@router.get("/timesheet-policy", response_model=TimesheetPolicySettingsRead)
def get_timesheet_policy_settings():
    """Effective org timesheet lock policy (env-backed pack for R2)."""
    from app.core.timesheet_locking import timesheet_policy_dict

    return TimesheetPolicySettingsRead.model_validate(timesheet_policy_dict())


@router.get("/legal-entities", response_model=list[LegalEntityRead])
def get_legal_entities(db: Session = Depends(get_db)):
    from app.services.legal_entity_service import list_legal_entities

    return [LegalEntityRead.model_validate(row) for row in list_legal_entities(db)]


@router.post(
    "/legal-entities",
    response_model=LegalEntityRead,
    dependencies=admin_access,
)
def create_legal_entity(payload: LegalEntityCreate, db: Session = Depends(get_db)):
    from app.models.enterprise import LegalEntity
    from app.services.legal_entity_service import ensure_default_legal_entity

    ensure_default_legal_entity(db)
    if payload.is_default:
        for row in db.scalars(select(LegalEntity)).all():
            row.is_default = False
            db.add(row)
    row = LegalEntity(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return LegalEntityRead.model_validate(row)


@router.patch(
    "/notifications",
    response_model=NotificationSettingsRead,
    dependencies=admin_access,
)
def patch_notification_settings(
    payload: NotificationSettingsUpdate, db: Session = Depends(get_db)
):
    return update_notification_settings(db, payload)


def _email_settings_read(settings) -> EmailSettingsRead:
    return EmailSettingsRead(
        id=settings.id,
        enabled=settings.enabled,
        provider_type=getattr(settings, "provider_type", "zoho") or "zoho",
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        smtp_username=settings.smtp_username,
        has_password=bool(settings.smtp_password_encrypted),
        use_tls=settings.use_tls,
        use_ssl=settings.use_ssl,
        sender_name=settings.sender_name,
        sender_email=settings.sender_email,
        reply_to_email=getattr(settings, "reply_to_email", None),
        company_signature=getattr(settings, "company_signature", None),
        connection_status=getattr(settings, "connection_status", None),
        connection_checked_at=getattr(settings, "connection_checked_at", None),
        connection_message=getattr(settings, "connection_message", None),
    )


@router.get("/email", response_model=EmailSettingsRead, dependencies=admin_access)
def get_email_settings(db: Session = Depends(get_db)):
    return _email_settings_read(get_or_create_email_settings(db))


@router.patch("/email", response_model=EmailSettingsRead, dependencies=admin_access)
def patch_email_settings(payload: EmailSettingsUpdate, db: Session = Depends(get_db)):
    return _email_settings_read(update_email_settings(db, payload))


@router.post("/email/test", dependencies=admin_access)
def test_email_settings(payload: EmailTestRequest, db: Session = Depends(get_db)):
    from app.services.email_service import send_test_email

    try:
        send_test_email(db, to_address=payload.to_address)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return {"sent": True}


@router.post("/email/test-connection", dependencies=admin_access)
def test_email_connection(db: Session = Depends(get_db)):
    from app.schemas.communication import EmailConnectionStatus
    from app.services.email.engine import EmailService

    result = EmailService(db).test_connection()
    settings = get_or_create_email_settings(db)
    return EmailConnectionStatus(
        status=settings.connection_status,
        checked_at=settings.connection_checked_at,
        message=settings.connection_message,
        success=result.success,
    )


@router.post("/email/apply-zoho-defaults", response_model=EmailSettingsRead, dependencies=admin_access)
def apply_zoho_defaults(db: Session = Depends(get_db)):
    from app.services.email.providers.zoho_provider import ZohoProvider

    settings = get_or_create_email_settings(db)
    ZohoProvider.apply_defaults(settings)
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return _email_settings_read(settings)


@router.get("/email/templates", response_model=list[EmailTemplateRead], dependencies=admin_access)
def get_email_templates(db: Session = Depends(get_db)):
    return list_email_templates(db)


@router.patch(
    "/email/templates/{template_id}",
    response_model=EmailTemplateRead,
    dependencies=admin_access,
)
def patch_email_template(
    template_id: UUID,
    payload: EmailTemplateUpdate,
    db: Session = Depends(get_db),
):
    template = update_email_template(db, template_id, payload)
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    return template


@router.get("/holidays", response_model=list[HolidayRead])
def list_holidays(db: Session = Depends(get_db)):
    return holiday.list(db)


@router.post("/holidays", response_model=HolidayRead, dependencies=admin_access)
def create_holiday(payload: HolidayCreate, db: Session = Depends(get_db)):
    return holiday.create(db, payload)


@router.patch("/holidays/{holiday_id}", response_model=HolidayRead, dependencies=admin_access)
def update_holiday(holiday_id: UUID, payload: HolidayUpdate, db: Session = Depends(get_db)):
    row = holiday.update(db, holiday_id, payload)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Holiday not found")
    return row


@router.delete("/holidays/{holiday_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_access)
def delete_holiday(holiday_id: UUID, db: Session = Depends(get_db)):
    if not holiday.delete(db, holiday_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Holiday not found")


@router.get("/departments", response_model=list[DepartmentRead])
def list_departments(db: Session = Depends(get_db)):
    return department.list(db)


@router.post("/departments", response_model=DepartmentRead, dependencies=admin_access)
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db)):
    return department.create(db, payload)


@router.patch("/departments/{department_id}", response_model=DepartmentRead, dependencies=admin_access)
def update_department(
    department_id: UUID, payload: DepartmentUpdate, db: Session = Depends(get_db)
):
    row = department.update(db, department_id, payload)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    return row


@router.get("/contact-types", response_model=list[ContactTypeRead])
def get_contact_types(db: Session = Depends(get_db)):
    return list_contact_types(db)


@router.get("/skills", response_model=list[SkillRead], dependencies=[Depends(get_current_user)])
def get_skills(db: Session = Depends(get_db)):
    return list_skills(db)


@router.get("/disciplines", response_model=list[EngineeringDisciplineRead])
def get_disciplines(db: Session = Depends(get_db)):
    return list_disciplines(db)


@router.get("/users/{user_id}/skills", response_model=list[UserSkillRead])
def get_user_skills(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not resolve_skill_access(db, current_user).can_view_profile(db, user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Skill profile access denied")
    rows = [row for row in list_user_skills(db, user_id) if row.status != STATUS_ARCHIVED]
    return [
        UserSkillRead(
            id=row.id,
            user_id=row.user_id,
            skill_id=row.skill_id,
            skill_name=row.skill.name if row.skill else None,
            proficiency=row.proficiency,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        for row in rows
    ]


@router.put("/users/{user_id}/skills", response_model=list[UserSkillRead], dependencies=admin_access)
def set_user_skills(
    user_id: UUID,
    payload: list[UserSkillCreate],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        rows = legacy_replace(
            db, user_id=user_id, items=[(item.skill_id, item.proficiency) for item in payload], actor=current_user
        )
    except SkillError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    db.commit()
    for row in rows:
        db.refresh(row)
    return [
        UserSkillRead(
            id=row.id,
            user_id=row.user_id,
            skill_id=row.skill_id,
            skill_name=row.skill.name if row.skill else None,
            proficiency=row.proficiency,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        for row in rows
    ]
