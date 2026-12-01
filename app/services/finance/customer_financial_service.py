"""Customer / project financial aggregation from the central quote status engine.

Single source of truth: calculate_awarded_quote_financial_status per quote,
then roll up to project and customer. No parallel masters.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.finance import Quote
from app.models.models import Customer, Project
from app.services.finance.payment_terms_service import (
    DEFAULT_DUE_SOON_DAYS,
    payment_timing_status,
)
from app.services.finance.fx_service import locked_inr_per_unit, reporting_completeness
from app.services.finance.quote_cash_ledger_service import (
    STATUS_OVER_INVOICED_REQUIRES_REVIEW,
    _current_revision,
    calculate_awarded_quote_financial_status,
)


def _d(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))


def is_quote_financially_closed(cash: dict) -> bool:
    """No billable remaining, no outstanding, no unresolved over-invoice exception."""
    if cash.get("financial_status") == STATUS_OVER_INVOICED_REQUIRES_REVIEW:
        return False
    if cash.get("is_over_invoiced"):
        return False
    remaining = _d(cash.get("remaining_to_invoice"))
    outstanding = _d(cash.get("outstanding_amount", cash.get("balance_due")))
    invoiced = _d(cash.get("invoiced_amount", cash.get("total_invoiced")))
    # Never closed if nothing was ever awarded and nothing invoiced — treat as inactive/not closed
    awarded = _d(cash.get("awarded_amount", cash.get("quoted_revenue")))
    if awarded <= 0 and invoiced <= 0:
        return False
    return remaining <= Decimal("0.01") and outstanding <= Decimal("0.01")


def allocate_invoice_outstanding(
    invoice_lines: list,
    total_paid: Decimal,
) -> list[dict]:
    """FIFO allocate quote-level payments onto invoice lines for aging."""
    remaining_paid = _d(total_paid)
    rows: list[dict] = []
    ordered = sorted(
        invoice_lines,
        key=lambda line: (line.line_date or date.min, line.sort_order or 0),
    )
    for line in ordered:
        amount = _d(line.amount)
        applied = min(amount, remaining_paid)
        remaining_paid -= applied
        outstanding = max(Decimal("0.00"), amount - applied)
        rows.append(
            {
                "invoice_line": line,
                "invoice_amount": amount,
                "paid_amount": applied,
                "outstanding": outstanding,
            }
        )
    return rows


def enrich_quote_financial_snapshot(cash: dict) -> dict:
    """Add is_financially_closed to a quote status snapshot."""
    closed = is_quote_financially_closed(cash)
    return {
        **cash,
        "is_financially_closed": closed,
        "finance_lifecycle": "closed" if closed else "active",
    }


def list_quote_financial_snapshots(
    db: Session,
    *,
    team_id: UUID | None = None,
    customer_id: UUID | None = None,
    project_id: UUID | None = None,
) -> list[dict]:
    stmt = (
        select(Quote)
        .where(Quote.is_active.is_(True))
        .options(
            selectinload(Quote.invoice_lines),
            selectinload(Quote.payment_lines),
        )
    )
    if team_id is not None:
        stmt = stmt.where(Quote.team_id == team_id)
    if customer_id is not None:
        stmt = stmt.where(Quote.customer_id == customer_id)
    if project_id is not None:
        stmt = stmt.where(Quote.project_id == project_id)

    out: list[dict] = []
    for quote in db.scalars(stmt).all():
        cash = enrich_quote_financial_snapshot(
            calculate_awarded_quote_financial_status(db, quote)
        )
        revision = _current_revision(db, quote)
        inr_per_unit = locked_inr_per_unit(
            quote.currency_code,
            revision.quoted_revenue if revision else cash.get("quoted_revenue"),
            revision.base_quoted_revenue_inr if revision else None,
            revision.fx_rate if revision else None,
        )
        out.append(
            {
                "quote_id": quote.id,
                "project_id": quote.project_id,
                "customer_id": quote.customer_id,
                "tool_number": quote.tool_number,
                "external_quote_number": quote.external_quote_number,
                "currency_code": quote.currency_code,
                "inr_per_unit": inr_per_unit,
                **{k: cash[k] for k in cash if k not in {"invoice_lines", "payment_lines", "hours"}},
                "invoice_lines": cash.get("invoice_lines") or [],
                "payment_lines": cash.get("payment_lines") or [],
                "hours": cash.get("hours") or {},
            }
        )
    return out


def _inr(native, rate: Decimal | None) -> Decimal | None:
    """Convert one native amount. None means the document is unresolved, not worth zero."""
    if rate is None:
        return None
    return (_d(native) * rate).quantize(Decimal("0.01"))


def _sum_inr(snapshots: list[dict], field: str) -> Decimal:
    total = Decimal("0.00")
    for snapshot in snapshots:
        converted = _inr(snapshot.get(field), snapshot.get("inr_per_unit"))
        if converted is None:
            continue
        total += converted
    return total.quantize(Decimal("0.01"))


def aggregate_customer_financial_summary(
    db: Session,
    *,
    customer_id: UUID,
    team_id: UUID | None = None,
    today: date | None = None,
    due_soon_days: int = DEFAULT_DUE_SOON_DAYS,
    lifecycle: str | None = None,  # active | closed | None
) -> dict:
    """Authoritative customer roll-up from quote financial status + invoice aging."""
    today = today or date.today()
    customer = db.get(Customer, customer_id)
    if customer is None:
        return {"customer_id": str(customer_id), "error": "Customer not found"}

    snapshots = list_quote_financial_snapshots(
        db, team_id=team_id, customer_id=customer_id
    )
    if lifecycle in {"active", "closed"}:
        want_closed = lifecycle == "closed"
        snapshots = [s for s in snapshots if bool(s.get("is_financially_closed")) == want_closed]

    awarded = _sum_inr(snapshots, "awarded_amount")
    invoiced = _sum_inr(snapshots, "invoiced_amount")
    to_invoice = _sum_inr(snapshots, "remaining_to_invoice")
    collected = _sum_inr(snapshots, "paid_amount")
    outstanding = _sum_inr(snapshots, "outstanding_amount")
    closed_waived = _sum_inr(snapshots, "closed_balance_amount")
    unconverted = [s for s in snapshots if s.get("inr_per_unit") is None]

    # Project counts (unique project_ids; quotes without project count as separate keys)
    project_ids = {s.get("project_id") for s in snapshots if s.get("project_id")}
    active_projects = {
        s.get("project_id")
        for s in snapshots
        if s.get("project_id") and not s.get("is_financially_closed")
    }
    # Project is closed only when ALL its quotes are closed
    project_closed: set[UUID] = set()
    for pid in project_ids:
        quotes_for = [s for s in snapshots if s.get("project_id") == pid]
        if quotes_for and all(s.get("is_financially_closed") for s in quotes_for):
            project_closed.add(pid)
    active_projects = project_ids - project_closed

    status_breakdown: dict[str, dict] = {}
    for s in snapshots:
        key = str(s.get("financial_status") or "unknown")
        bucket = status_breakdown.setdefault(
            key, {"count": 0, "awarded": Decimal("0.00"), "outstanding": Decimal("0.00")}
        )
        bucket["count"] += 1
        awarded_inr = _inr(s.get("awarded_amount"), s.get("inr_per_unit"))
        outstanding_inr = _inr(s.get("outstanding_amount"), s.get("inr_per_unit"))
        if awarded_inr is not None:
            bucket["awarded"] += awarded_inr
        if outstanding_inr is not None:
            bucket["outstanding"] += outstanding_inr

    # Receivable aging from invoice lines (FIFO paid)
    aging = {
        "not_yet_due": Decimal("0.00"),
        "due_soon": Decimal("0.00"),
        "due_today": Decimal("0.00"),
        "overdue": Decimal("0.00"),
        "1_30_overdue": Decimal("0.00"),
        "31_60_overdue": Decimal("0.00"),
        "61_90_overdue": Decimal("0.00"),
        "90_plus_overdue": Decimal("0.00"),
        "aging_unavailable": Decimal("0.00"),
        "paid": Decimal("0.00"),
    }
    terms_counts: dict[str, int] = {}
    invoice_rows: list[dict] = []
    unconverted_invoice_count = 0

    for s in snapshots:
        allocations = allocate_invoice_outstanding(
            list(s.get("invoice_lines") or []), _d(s.get("paid_amount"))
        )
        rate = s.get("inr_per_unit")
        for alloc in allocations:
            line = alloc["invoice_line"]
            ostand_native = alloc["outstanding"]
            ostand = _inr(ostand_native, rate)
            if rate is None and ostand_native > 0:
                unconverted_invoice_count += 1
            terms_label = getattr(line, "payment_terms", None) or "Unknown"
            terms_counts[terms_label] = terms_counts.get(terms_label, 0) + 1
            timing = payment_timing_status(
                due_date=getattr(line, "due_date", None),
                outstanding=ostand_native,
                invoiced=alloc["invoice_amount"],
                paid=alloc["paid_amount"],
                today=today,
                due_soon_days=due_soon_days,
            )
            bucket = timing["aging_bucket"]
            if rate is not None and bucket in aging:
                aging[bucket] += ostand
            if rate is not None and ostand > 0:
                if timing["payment_timing_status"] == "OVERDUE":
                    aging["overdue"] += ostand
                elif timing["payment_timing_status"] == "DUE_SOON":
                    aging["due_soon"] += ostand
                elif timing["payment_timing_status"] == "DUE_TODAY":
                    aging["due_today"] += ostand
                elif timing["payment_timing_status"] == "NOT_YET_DUE":
                    aging["not_yet_due"] += ostand
            invoice_rows.append(
                {
                    "invoice_line_id": str(line.id),
                    "quote_id": str(s["quote_id"]),
                    "project_id": str(s["project_id"]) if s.get("project_id") else None,
                    "tool_number": s.get("tool_number"),
                    "invoice_number": getattr(line, "invoice_number", None),
                    "invoice_date": line.line_date.isoformat() if line.line_date else None,
                    "due_date": line.due_date.isoformat() if getattr(line, "due_date", None) else None,
                    "payment_terms": getattr(line, "payment_terms", None),
                    "payment_terms_days": getattr(line, "payment_terms_days", None),
                    "payment_terms_source": getattr(line, "payment_terms_source", None),
                    "currency_code": s.get("currency_code"),
                    "invoice_amount": alloc["invoice_amount"],
                    "paid_amount": alloc["paid_amount"],
                    "outstanding": ostand_native,
                    "outstanding_inr": ostand,
                    **timing,
                }
            )

    to_be_invoiced_projects = {
        s.get("project_id")
        for s in snapshots
        if s.get("project_id") and _d(s.get("remaining_to_invoice")) > Decimal("0.01")
    }
    payment_pending_projects = {
        s.get("project_id")
        for s in snapshots
        if s.get("project_id") and _d(s.get("outstanding_amount")) > Decimal("0.01")
    }

    quotes_out = []
    future_ms = Decimal("0.00")
    ready_ms = Decimal("0.00")
    from app.services.finance.payment_schedule_service import (
        list_customer_milestones,
        summarize_quote_payment_schedule,
    )
    from app.models.finance import Quote as QuoteModel

    for s in snapshots:
        project = db.get(Project, s["project_id"]) if s.get("project_id") else None
        quote_obj = db.get(QuoteModel, s["quote_id"])
        schedule = None
        if quote_obj is not None:
            schedule = summarize_quote_payment_schedule(db, quote=quote_obj, as_of=today)
            future_part = _inr(schedule.get("future_milestone_amount"), s.get("inr_per_unit"))
            ready_part = _inr(schedule.get("ready_to_invoice_amount"), s.get("inr_per_unit"))
            if future_part is not None:
                future_ms += future_part
            if ready_part is not None:
                ready_ms += ready_part
        rate = s.get("inr_per_unit")
        quotes_out.append(
            {
                "quote_id": str(s["quote_id"]),
                "project_id": str(s["project_id"]) if s.get("project_id") else None,
                "project_name": project.part_description if project else None,
                "tool_number": s.get("tool_number"),
                "external_quote_number": s.get("external_quote_number"),
                "currency_code": s.get("currency_code"),
                "reporting_currency": "INR",
                "conversion_available": rate is not None,
                "awarded": _d(s.get("awarded_amount")),
                "awarded_inr": _inr(s.get("awarded_amount"), rate) if rate is not None else None,
                "invoiced": _d(s.get("invoiced_amount")),
                "invoiced_inr": _inr(s.get("invoiced_amount"), rate) if rate is not None else None,
                "to_invoice": _d(s.get("remaining_to_invoice")),
                "to_invoice_inr": _inr(s.get("remaining_to_invoice"), rate) if rate is not None else None,
                "paid": _d(s.get("paid_amount")),
                "paid_inr": _inr(s.get("paid_amount"), rate) if rate is not None else None,
                "outstanding": _d(s.get("outstanding_amount")),
                "outstanding_inr": _inr(s.get("outstanding_amount"), rate) if rate is not None else None,
                "invoice_percentage": s.get("invoice_percentage"),
                "collection_percentage": s.get("collection_percentage"),
                "financial_status": s.get("financial_status"),
                "hours_status": s.get("hours_status"),
                "quoted_hours": s.get("quoted_hours"),
                "invoiced_hours": s.get("invoiced_hours"),
                "remaining_hours": s.get("remaining_hours"),
                "closed_balance_hours": s.get("closed_balance_hours"),
                "is_financially_closed": s.get("is_financially_closed"),
                "payment_schedule": schedule,
            }
        )

    # Analytical payment history (does not affect contractual due dates)
    paid_invoices = [r for r in invoice_rows if _d(r.get("outstanding")) <= Decimal("0.01")]
    days_to_pay: list[int] = []
    for r in paid_invoices:
        inv_d = r.get("invoice_date")
        due_d = r.get("due_date")
        # Use paid conceptually as due when fully paid without tracking pay date on line
        if inv_d and due_d:
            try:
                from datetime import date as date_cls

                i = date_cls.fromisoformat(inv_d)
                d = date_cls.fromisoformat(due_d)
                days_to_pay.append(max(0, (d - i).days))
            except ValueError:
                pass
    overdue_invoices = [
        r for r in invoice_rows if r.get("payment_timing_status") == "OVERDUE"
    ]
    partial_invoices = [
        r for r in invoice_rows if r.get("payment_timing_status") == "PARTIALLY_PAID"
    ]
    payment_history = {
        "total_invoiced": invoiced,
        "total_paid": collected,
        "total_outstanding": outstanding,
        "overdue_amount": aging["overdue"],
        "not_yet_due": aging["not_yet_due"],
        "average_days_to_payment": (
            round(sum(days_to_pay) / len(days_to_pay), 1) if days_to_pay else None
        ),
        "number_of_invoices": len(invoice_rows),
        "fully_paid_invoices": len(paid_invoices),
        "partially_paid_invoices": len(partial_invoices),
        "overdue_invoices": len(overdue_invoices),
    }
    schedule_defaults = [
        {
            "id": str(m.id),
            "sequence": m.sequence,
            "name": m.name,
            "percentage": float(m.percentage) if m.percentage is not None else None,
            "fixed_amount": float(m.fixed_amount) if m.fixed_amount is not None else None,
            "trigger_type": m.trigger_type,
            "payment_timing": m.payment_timing,
            "payment_terms_days": m.payment_terms_days,
        }
        for m in list_customer_milestones(db, customer.id)
    ]

    return {
        "customer_id": str(customer.id),
        "customer_name": customer.name,
        "customer_code": customer.code,
        "default_payment_model": getattr(customer, "default_payment_model", None),
        "default_payment_terms": getattr(customer, "default_payment_terms", None),
        "default_payment_terms_days": getattr(customer, "default_payment_terms_days", None),
        "default_payment_terms_description": getattr(
            customer, "default_payment_terms_description", None
        ),
        "default_currency_code": getattr(customer, "default_currency_code", None),
        "tax_registration_number": getattr(customer, "tax_registration_number", None),
        "as_of": today.isoformat(),
        "reporting_currency": "INR",
        "conversion_method": "locked_quote_revision_rate",
        **reporting_completeness(len(unconverted)),
        "unconverted_quote_count": len(unconverted),
        "unconverted_quotes": [
            {
                "quote_id": str(s["quote_id"]),
                "external_quote_number": s.get("external_quote_number"),
                "currency_code": s.get("currency_code"),
                "awarded": _d(s.get("awarded_amount")),
            }
            for s in unconverted
        ],
        "unconverted_invoice_count": unconverted_invoice_count,
        "lifecycle_filter": lifecycle,
        "totals": {
            "awarded": awarded,
            "invoiced": invoiced,
            "to_be_invoiced": to_invoice,
            "collected": collected,
            "outstanding": outstanding,
            "closed_waived": closed_waived,
            "future_milestone": future_ms,
            "ready_to_invoice": ready_ms,
        },
        "projects": {
            "active": len(active_projects),
            "financially_closed": len(project_closed),
            "to_be_invoiced": len(to_be_invoiced_projects),
            "payment_pending": len(payment_pending_projects),
        },
        "status_breakdown": {
            k: {
                "count": v["count"],
                "awarded": v["awarded"],
                "outstanding": v["outstanding"],
            }
            for k, v in status_breakdown.items()
        },
        "receivables": aging,
        "payment_history": payment_history,
        "payment_schedule_defaults": schedule_defaults,
        "payment_terms_summary": [
            {"payment_terms": k, "invoice_count": v}
            for k, v in sorted(terms_counts.items(), key=lambda x: (-x[1], x[0]))
        ],
        "quotes": quotes_out,
        "invoices": invoice_rows,
    }


def project_financial_summary(
    db: Session,
    *,
    project_id: UUID,
    team_id: UUID | None = None,
) -> dict:
    """Aggregate all awarded quotes on a project — active until every quote is closed."""
    project = db.get(Project, project_id)
    snapshots = list_quote_financial_snapshots(
        db, team_id=team_id, project_id=project_id
    )
    closed = bool(snapshots) and all(s.get("is_financially_closed") for s in snapshots)
    unconverted = [s for s in snapshots if s.get("inr_per_unit") is None]
    return {
        "project_id": str(project_id),
        "project_name": project.part_description if project else None,
        "customer_id": str(project.customer_id) if project else None,
        "reporting_currency": "INR",
        "is_financially_closed": closed,
        "finance_lifecycle": "closed" if closed else "active",
        "quote_count": len(snapshots),
        **reporting_completeness(len(unconverted)),
        "unconverted_quote_count": len(unconverted),
        "awarded": _sum_inr(snapshots, "awarded_amount"),
        "invoiced": _sum_inr(snapshots, "invoiced_amount"),
        "to_be_invoiced": _sum_inr(snapshots, "remaining_to_invoice"),
        "collected": _sum_inr(snapshots, "paid_amount"),
        "outstanding": _sum_inr(snapshots, "outstanding_amount"),
        "quotes": [
            {
                "quote_id": str(s["quote_id"]),
                "currency_code": s.get("currency_code"),
                "conversion_available": s.get("inr_per_unit") is not None,
                "financial_status": s.get("financial_status"),
                "is_financially_closed": s.get("is_financially_closed"),
                "awarded": _d(s.get("awarded_amount")),
                "awarded_inr": _inr(s.get("awarded_amount"), s.get("inr_per_unit"))
                if s.get("inr_per_unit") is not None
                else None,
                "outstanding": _d(s.get("outstanding_amount")),
                "remaining_to_invoice": _d(s.get("remaining_to_invoice")),
            }
            for s in snapshots
        ],
    }


__all__ = [
    "aggregate_customer_financial_summary",
    "allocate_invoice_outstanding",
    "enrich_quote_financial_snapshot",
    "is_quote_financially_closed",
    "list_quote_financial_snapshots",
    "project_financial_summary",
]
