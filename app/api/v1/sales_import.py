"""Sales workbook preparation. The dry run does not create or change customers."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.auth_deps import get_current_user
from app.api.deps import get_db
from app.core.access_control import SPECIAL_CONFIGURE_SALES_LOOKUPS
from app.core.permissions import is_admin, user_holds_special
from app.models.models import Customer, User
from app.models.sales import SalesAccountType, SalesRelationshipStatus
from app.models.sales_import import SalesImportBatch, SalesImportException, SalesImportRun, SalesLookupMapping
from app.services.sales_exception import (
    account_context,
    approve_for_future_import,
    assign_exception,
    classify_exception,
    decide_mapping,
    exception_detail,
    list_exceptions,
    open_batch_review,
    propose_correction,
    public_mapping,
    set_parent,
    summary,
    _public_exception,
)
from app.services.sales_import_execute import authorize_import, execute_import, execution_view
from app.services.sales_full_import import execute_full_import, plan_full_import
from app.services.sales_supplemental import prepare_supplemental
from app.services.sales_import_prep import MAPPING_VERSION, mapping_report, prepare_workbook

router = APIRouter(prefix="/sales/import-prep", tags=["sales-import"])


class AuthorizeImport(BaseModel):
    scope: str
    expected_inserts: int
    statement: str


class ExecuteImport(BaseModel):
    confirm: bool = False


def _require(db: Session, user: User) -> None:
    if is_admin(db, user) or user_holds_special(db, user, SPECIAL_CONFIGURE_SALES_LOOKUPS):
        return
    raise HTTPException(status_code=403, detail="Sales import preparation is limited to administrators.")


def _batch_summary(row: SalesImportBatch) -> dict:
    return {
        "id": row.id,
        "source_filename": row.source_filename,
        "source_sha256": row.source_sha256,
        "source_version": row.source_version,
        "worksheet_name": row.worksheet_name,
        "prepared_by_id": row.prepared_by_id,
        "mapping_version": row.mapping_version,
        "validation_status": row.validation_status,
        "dry_run_status": row.dry_run_status,
        "import_executed": row.import_executed,
        "source_rows": row.source_rows,
        "valid_rows": row.valid_rows,
        "error_count": row.error_count,
        "warning_count": row.warning_count,
        "review_status": row.review_status,
        "notes": row.notes,
        "created_at": row.created_at,
        "live_write": False,
    }


@router.get("/mapping")
def get_mapping(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    return {"mapping_version": MAPPING_VERSION, "fields": mapping_report(), "live_write": False}


@router.get("/batches")
def list_batches(
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    rows = list(
        db.scalars(select(SalesImportBatch).order_by(SalesImportBatch.created_at.desc())).all()
    )
    return {"batches": [_batch_summary(row) for row in rows], "live_write": False}


@router.get("/batches/{batch_id}")
def get_batch(
    batch_id: UUID,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    row = db.get(SalesImportBatch, batch_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Import preparation batch was not found.")
    report = json.loads(row.report_json)
    return {"batch": _batch_summary(row), "report": report}


@router.post("/dry-run")
async def dry_run(
    workbook: UploadFile = File(...),
    worksheet: str | None = Form(default=None),
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    filename = workbook.filename or "upload.xlsx"
    content = await workbook.read()
    before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    accounts = [
        {"code": row.code or "", "name": row.name or "", "website": row.website or ""}
        for row in db.scalars(select(Customer)).all()
    ]
    account_types = {
        row.name.casefold()
        for row in db.scalars(select(SalesAccountType)).all()
        if row.name
    }
    statuses = {
        row.name.casefold()
        for row in db.scalars(select(SalesRelationshipStatus)).all()
        if row.name
    }
    owners = [
        f"{row.first_name or ''} {row.last_name or ''}".strip()
        for row in db.scalars(select(User)).all()
    ]
    try:
        report = prepare_workbook(
            content,
            filename,
            worksheet=worksheet or None,
            existing_accounts=accounts,
            account_types=account_types,
            relationship_statuses=statuses,
            owner_names=owners,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    after = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    if after != before:
        raise HTTPException(status_code=500, detail="The dry run changed the customer count and was rejected.")
    summary = report["summary"]
    validation = "ERRORS" if summary["invalid_records"] else "WARNINGS" if summary["warnings"] else "VALID"
    review = "REVIEW_REQUIRED" if summary["records_requiring_review"] else "NO_REVIEW_ITEMS"
    batch = SalesImportBatch(
        source_filename=filename,
        source_sha256=report["source"]["sha256"],
        source_version=report["source"]["version"],
        worksheet_name=report["source"]["worksheet"],
        prepared_by_id=actor.id,
        mapping_version=MAPPING_VERSION,
        validation_status=validation,
        dry_run_status="DRY_RUN_COMPLETE",
        import_executed=False,
        source_rows=summary["source_records"],
        valid_rows=summary["valid_records"],
        error_count=summary["invalid_records"],
        warning_count=summary["warnings"],
        review_status=review,
        notes="Dry run only. No customer record was created, changed, merged, or deleted.",
        report_json=json.dumps(report),
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    report["records"] = report["records"][:100]
    report["records_truncated"] = summary["source_records"] > 100
    return {"batch": _batch_summary(batch), "report": report, "customer_count_unchanged": True}


@router.post("/batches/{batch_id}/authorize")
def authorize_batch(
    batch_id: UUID,
    body: AuthorizeImport,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    batch = _batch_or_404(db, batch_id)
    try:
        run = authorize_import(
            db,
            batch,
            actor,
            scope=body.scope,
            expected_inserts=body.expected_inserts,
            statement=body.statement,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return execution_view(db, batch, run)


@router.post("/batches/{batch_id}/execute")
def execute_batch(
    batch_id: UUID,
    body: ExecuteImport,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    if body.confirm is not True:
        raise HTTPException(status_code=409, detail="Execution requires confirm=true after authorization.")
    batch = _batch_or_404(db, batch_id)
    before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    try:
        view = execute_import(db, batch, actor)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    after = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    view["customer_count_before"] = before
    view["customer_count_after"] = after
    return view


@router.get("/batches/{batch_id}/execution")
def get_execution(
    batch_id: UUID,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    batch = _batch_or_404(db, batch_id)
    run = db.scalar(select(SalesImportRun).where(SalesImportRun.batch_id == batch.id))
    return execution_view(db, batch, run)


class AssignReview(BaseModel):
    owner_user_id: UUID


class ClassifyReview(BaseModel):
    classification: str
    notes: str


class ApproveFuture(BaseModel):
    statement: str


class MappingDecision(BaseModel):
    decision: str
    target_label: str = ""
    notes: str


class CorrectionProposal(BaseModel):
    field_name: str
    proposed_value: str
    reason: str


class ParentLink(BaseModel):
    parent_customer_id: UUID | None = None


@router.post("/full-universe")
async def import_missing_accounts(
    workbook: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    content = await workbook.read()
    before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    try:
        result = execute_full_import(db, content, workbook.filename or "upload.xlsx", actor)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    result["customer_count_before"] = before
    return result


@router.post("/full-universe/preview")
async def preview_missing_accounts(
    workbook: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    content = await workbook.read()
    before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    try:
        plan = plan_full_import(content, workbook.filename or "upload.xlsx", db)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    after = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    public = {key: value for key, value in plan.items() if key not in {"rows", "report"}}
    public["customer_count"] = before
    public["projected_customer_count"] = before + plan["expected_inserts"]
    public["customer_count_unchanged"] = before == after
    return public


@router.post("/batches/{batch_id}/supplemental")
def prepare_supplemental_batch(
    batch_id: UUID,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    batch = _batch_or_404(db, batch_id)
    before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    try:
        report = prepare_supplemental(db, batch, actor)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    after = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    report["customer_count_unchanged"] = before == after
    return report


@router.post("/batches/{batch_id}/exceptions")
def open_exceptions(
    batch_id: UUID,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    batch = _batch_or_404(db, batch_id)
    try:
        return open_batch_review(db, batch, actor)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/exceptions/summary")
def exception_summary(
    batch_id: UUID | None = None,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    return summary(db, batch_id)


@router.get("/exceptions")
def get_exceptions(
    category: str | None = None,
    resolution_status: str | None = None,
    readiness_status: str | None = None,
    account_id: str | None = None,
    company_name: str | None = None,
    owner_user_id: UUID | None = None,
    batch_id: UUID | None = None,
    severity: str | None = None,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    rows = list_exceptions(
        db,
        category=category,
        resolution_status=resolution_status,
        readiness_status=readiness_status,
        account_id=account_id,
        company_name=company_name,
        owner_user_id=owner_user_id,
        batch_id=batch_id,
        severity=severity,
    )
    return {"exceptions": [_public_exception(row) for row in rows], "import_executed": False}


@router.get("/exceptions/{exception_id}")
def get_exception(
    exception_id: UUID,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    row = _exception_or_404(db, exception_id)
    return exception_detail(db, row)


@router.post("/exceptions/{exception_id}/assign")
def post_assign(
    exception_id: UUID,
    body: AssignReview,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    row = _exception_or_404(db, exception_id)
    owner = db.get(User, body.owner_user_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="The reviewer was not found.")
    return _public_exception(assign_exception(db, row, actor, owner))


@router.post("/exceptions/{exception_id}/classify")
def post_classify(
    exception_id: UUID,
    body: ClassifyReview,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    row = _exception_or_404(db, exception_id)
    try:
        updated = classify_exception(db, row, actor, body.classification, body.notes)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _public_exception(updated)


@router.post("/exceptions/{exception_id}/approve-future")
def post_approve_future(
    exception_id: UUID,
    body: ApproveFuture,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    row = _exception_or_404(db, exception_id)
    before = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    try:
        updated = approve_for_future_import(db, row, actor, body.statement)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    after = int(db.scalar(select(func.count()).select_from(Customer)) or 0)
    payload = _public_exception(updated)
    payload["customer_count_unchanged"] = before == after
    return payload


@router.post("/exceptions/{exception_id}/corrections")
def post_correction(
    exception_id: UUID,
    body: CorrectionProposal,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    row = _exception_or_404(db, exception_id)
    try:
        correction = propose_correction(db, row, actor, body.field_name, body.proposed_value, body.reason)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"id": correction.id, "approval_status": correction.approval_status, "applied_at": correction.applied_at}


@router.get("/mappings")
def get_mappings(
    batch_id: UUID | None = None,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    stmt = select(SalesLookupMapping).order_by(SalesLookupMapping.category, SalesLookupMapping.source_value)
    if batch_id is not None:
        stmt = stmt.where(SalesLookupMapping.batch_id == batch_id)
    return {"mappings": [public_mapping(row) for row in db.scalars(stmt).all()]}


@router.post("/mappings/{mapping_id}/decide")
def post_mapping_decision(
    mapping_id: UUID,
    body: MappingDecision,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    row = db.get(SalesLookupMapping, mapping_id)
    if row is None:
        raise HTTPException(status_code=404, detail="The mapping was not found.")
    try:
        updated = decide_mapping(db, row, actor, body.decision, body.target_label, body.notes)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return public_mapping(updated)


@router.get("/accounts/{customer_id}/context")
def get_account_context(
    customer_id: UUID,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="The customer was not found.")
    return account_context(db, customer)


@router.post("/accounts/{customer_id}/parent")
def post_parent(
    customer_id: UUID,
    body: ParentLink,
    db: Session = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> dict:
    _require(db, actor)
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="The customer was not found.")
    try:
        updated = set_parent(db, customer, body.parent_customer_id, actor)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return account_context(db, updated)


def _exception_or_404(db: Session, exception_id: UUID) -> SalesImportException:
    row = db.get(SalesImportException, exception_id)
    if row is None:
        raise HTTPException(status_code=404, detail="The exception was not found.")
    return row


def _batch_or_404(db: Session, batch_id: UUID) -> SalesImportBatch:
    row = db.get(SalesImportBatch, batch_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Import preparation batch was not found.")
    return row
