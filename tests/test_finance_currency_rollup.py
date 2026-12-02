"""Reporting totals convert each transaction once at the locked quote rate.

Original amounts stay in the transaction currency. A missing or 1:1 rate on a
foreign-currency quote is excluded from INR totals instead of being treated as rupees.
"""

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select

from app.db.phase23_finance_team_scope_schema_sync import ensure_corporate_shared_services_team
from app.models.finance import Quote, QuoteRevision
from app.models.models import Customer, User
from app.services.finance.customer_financial_service import (
    aggregate_customer_financial_summary,
    project_financial_summary,
)
from app.services.finance.fx_service import locked_inr_amount, locked_inr_per_unit
from app.services.finance.fy_turnover_service import build_fy_turnover_control, quote_ledger_inr
from app.services.management.access import resolve_access
from app.services.management.business import build_business
from app.services.management.filters import CockpitFilters, fy_period
from tests.conftest import IDS


def test_locked_rate_does_not_assume_one_to_one():
    assert locked_inr_per_unit("INR", Decimal("390"), Decimal("390"), Decimal("1")) == Decimal("1")
    rate = locked_inr_per_unit("USD", Decimal("390"), Decimal("36678.52"), Decimal("94.047487"))
    assert rate is not None
    assert locked_inr_amount("USD", Decimal("390"), Decimal("36678.52"), rate) == Decimal("36678.52")
    assert locked_inr_per_unit("USD", Decimal("390"), Decimal("390"), Decimal("1")) is None
    assert locked_inr_per_unit("EUR", Decimal("10"), Decimal("0"), Decimal("1")) is None
    assert locked_inr_amount("USD", Decimal("390"), Decimal("390"), Decimal("1")) is None
    # Explicit rate above 1 is used when the stored base was not a real conversion.
    assert locked_inr_per_unit("USD", Decimal("390"), Decimal("390"), Decimal("94.05")) == Decimal("94.05")
    assert locked_inr_per_unit("USD", Decimal("390"), Decimal("390"), Decimal("0")) is None
    assert locked_inr_per_unit("USD", Decimal("390"), Decimal("390"), Decimal("-1")) is None
    assert locked_inr_amount("EUR", Decimal("10"), Decimal("10"), Decimal("0")) is None


def _customer(session) -> Customer:
    customer = session.scalar(select(Customer).where(Customer.name == "Prosohm Test Customer"))
    assert customer is not None
    return customer


def _create_quote(client, auth_headers, team_id, customer_id, **overrides):
    body = {
        "team_id": str(team_id),
        "customer_id": str(customer_id),
        "tool_number": "FX-ROLLUP",
        "quoted_revenue": "1000.00",
        "external_quote_number": "QT-FX-ROLLUP",
        "currency_code": "INR",
        "quoted_date": "2026-07-01",
        "create_project": True,
    }
    body.update(overrides)
    created = client.post("/api/v1/finance/quotes/manual", headers=auth_headers, json=body)
    assert created.status_code == 200, created.text
    return created.json()["items"][0]["quote_id"]


def test_customer_and_project_summaries_use_locked_inr(client, auth_headers, session):
    team = ensure_corporate_shared_services_team(session)
    customer = _customer(session)
    session.commit()

    usd_id = _create_quote(
        client,
        auth_headers,
        team.id,
        customer.id,
        tool_number="FX-ROLLUP-USD",
        external_quote_number="QT-FX-ROLLUP-USD",
        currency_code="USD",
        quoted_revenue="390.00",
    )
    inr_id = _create_quote(
        client,
        auth_headers,
        team.id,
        customer.id,
        tool_number="FX-ROLLUP-INR",
        external_quote_number="QT-FX-ROLLUP-INR",
        currency_code="INR",
        quoted_revenue="200.00",
    )
    eur_id = _create_quote(
        client,
        auth_headers,
        team.id,
        customer.id,
        tool_number="FX-ROLLUP-EUR",
        external_quote_number="QT-FX-ROLLUP-EUR",
        currency_code="EUR",
        quoted_revenue="10.00",
    )
    broken_id = _create_quote(
        client,
        auth_headers,
        team.id,
        customer.id,
        tool_number="FX-ROLLUP-BROKEN",
        external_quote_number="QT-FX-ROLLUP-BROKEN",
        currency_code="USD",
        quoted_revenue="50.00",
    )
    revision = session.scalar(
        select(QuoteRevision).where(QuoteRevision.quote_id == UUID(broken_id))
    )
    revision.base_quoted_revenue_inr = revision.quoted_revenue
    revision.fx_rate = Decimal("1")
    session.commit()

    invoice = client.post(
        f"/api/v1/finance/quotes/{usd_id}/invoice-lines",
        headers=auth_headers,
        json={"amount": "100.00", "line_date": "2026-07-15", "notes": "partial"},
    )
    assert invoice.status_code == 201, invoice.text
    payment = client.post(
        f"/api/v1/finance/quotes/{usd_id}/payment-lines",
        headers=auth_headers,
        json={"amount": "40.00", "line_date": "2026-07-20", "reference": "part"},
    )
    assert payment.status_code == 201, payment.text

    summary = aggregate_customer_financial_summary(session, customer_id=customer.id, team_id=team.id)
    by_id = {row["quote_id"]: row for row in summary["quotes"]}
    assert by_id[str(usd_id)]["awarded"] == Decimal("390.00")
    assert by_id[str(usd_id)]["currency_code"] == "USD"
    assert by_id[str(usd_id)]["awarded_inr"] == Decimal("32565.00")
    assert by_id[str(usd_id)]["invoiced_inr"] == Decimal("8350.00")
    assert by_id[str(usd_id)]["paid_inr"] == Decimal("3340.00")
    assert by_id[str(usd_id)]["outstanding_inr"] == Decimal("5010.00")
    assert by_id[str(inr_id)]["awarded_inr"] == Decimal("200.00")
    assert by_id[str(eur_id)]["awarded_inr"] == Decimal("900.00")
    assert by_id[str(broken_id)]["conversion_available"] is False
    assert by_id[str(broken_id)]["awarded"] == Decimal("50.00")
    assert by_id[str(broken_id)]["awarded_inr"] is None
    converted_awarded = sum(
        (row["awarded_inr"] for row in summary["quotes"] if row["awarded_inr"] is not None),
        Decimal("0.00"),
    )
    assert summary["totals"]["awarded"] == converted_awarded
    assert summary["reporting_currency"] == "INR"
    assert summary["totals_status"] == "incomplete"
    assert summary["incomplete_reason"] == "missing_locked_conversion_rate"
    assert summary["excluded_unconverted_count"] >= 1
    assert str(broken_id) in {row["quote_id"] for row in summary["unconverted_quotes"]}
    assert by_id[str(usd_id)]["to_invoice_inr"] == Decimal("24215.00")

    usd_quote = session.get(Quote, UUID(usd_id))
    project = project_financial_summary(session, project_id=usd_quote.project_id, team_id=team.id)
    assert project["awarded"] == Decimal("32565.00")
    assert project["invoiced"] == Decimal("8350.00")
    assert project["collected"] == Decimal("3340.00")
    assert project["quotes"][0]["awarded"] == Decimal("390.00")

    ledger = quote_ledger_inr(session, usd_quote)
    assert ledger["conversion_excluded"] is False
    assert ledger["awarded_inr"] == Decimal("32565.00")
    assert ledger["invoices"] == [(date(2026, 7, 15), Decimal("8350.00"))]
    assert ledger["payments"][0] == (date(2026, 7, 20), Decimal("3340.00"))
    assert ledger["outstanding_inr"] == Decimal("5010.00")

    broken = session.get(Quote, UUID(broken_id))
    excluded = quote_ledger_inr(session, broken)
    assert excluded["conversion_excluded"] is True
    assert excluded["awarded_inr"] is None
    assert excluded["outstanding_inr"] is None
    assert excluded["totals_status"] == "incomplete"
    assert excluded["invoices"] == []

    inr_quote = session.get(Quote, UUID(inr_id))
    assert quote_ledger_inr(session, inr_quote)["awarded_inr"] == Decimal("200.00")
    eur_quote = session.get(Quote, UUID(eur_id))
    assert quote_ledger_inr(session, eur_quote)["awarded_inr"] == Decimal("900.00")


def test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals(client, auth_headers, session):
    team = ensure_corporate_shared_services_team(session)
    session.commit()
    created = client.post(
        "/api/v1/customers",
        headers=auth_headers,
        json={"name": "Unconverted Only", "code": "FX-OMIT"},
    )
    assert created.status_code == 201, created.text
    customer_id = created.json()["id"]

    before = build_fy_turnover_control(session, team_id=team.id)
    broken_id = _create_quote(
        client,
        auth_headers,
        team.id,
        customer_id,
        tool_number="FX-OMIT-USD",
        external_quote_number="QT-FX-OMIT",
        currency_code="USD",
        quoted_revenue="50.00",
        quoted_date="2026-07-01",
    )
    revision = session.scalar(select(QuoteRevision).where(QuoteRevision.quote_id == UUID(broken_id)))
    revision.base_quoted_revenue_inr = revision.quoted_revenue
    revision.fx_rate = Decimal("1")
    session.commit()
    invoice = client.post(
        f"/api/v1/finance/quotes/{broken_id}/invoice-lines",
        headers=auth_headers,
        json={"amount": "50.00", "line_date": "2026-07-15", "notes": "unconverted"},
    )
    assert invoice.status_code == 201, invoice.text

    quote = session.get(Quote, UUID(broken_id))
    ledger = quote_ledger_inr(session, quote)
    assert ledger["conversion_excluded"] is True
    assert ledger["awarded_inr"] is None
    assert ledger["outstanding_inr"] is None

    after = build_fy_turnover_control(session, team_id=team.id)
    assert after["excluded_unconverted_quotes"] == before["excluded_unconverted_quotes"] + 1
    assert after["outstanding_receivables_inr"] == before["outstanding_receivables_inr"]
    assert after["fytd_turnover_inr"] == before["fytd_turnover_inr"]
    assert after["totals_status"] == "incomplete"

    access = resolve_access(session, session.get(User, IDS["user_admin"]))
    cockpit = build_business(
        session,
        access,
        CockpitFilters(fy_period(2026, 4), customer_id=UUID(customer_id), team_id=team.id),
        date(2026, 8, 1),
    )
    assert cockpit["visible"] is True
    assert cockpit["quotes_in_scope"] == 0
    assert any("1 quote(s) are excluded" in note for note in cockpit["notes"])
