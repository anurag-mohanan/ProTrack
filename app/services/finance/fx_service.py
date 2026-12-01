"""FX conversion helpers — amounts convert to company base INR at write time."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ProTrackValidationError
from app.models.finance import CompanyFinanceSettings, FxRate


BASE_CURRENCY = "INR"


def get_base_currency(db: Session) -> str:
    settings = db.scalar(
        select(CompanyFinanceSettings).where(CompanyFinanceSettings.is_active.is_(True))
    )
    return settings.base_currency if settings is not None else BASE_CURRENCY


def _lookup_rate(
    db: Session, *, from_currency: str, to_currency: str, on_date: date
) -> FxRate | None:
    return db.scalar(
        select(FxRate)
        .where(
            FxRate.from_currency == from_currency,
            FxRate.to_currency == to_currency,
            FxRate.effective_date <= on_date,
        )
        .order_by(FxRate.effective_date.desc())
        .limit(1)
    )


def resolve_fx_rate(
    db: Session,
    *,
    from_currency: str,
    on_date: date | None = None,
    to_currency: str | None = None,
    fetch_live: bool = True,
) -> Decimal:
    """Resolve currency → base rate for ``on_date``.

    When ``fetch_live`` is True (default), missing/stale seed rates are refreshed from
    the live market feed and stored as a dated ``fx_rates`` row. Callers still lock the
    returned rate onto each money row at write time — later refreshes never rewrite history.
    """
    base = to_currency or get_base_currency(db)
    source = from_currency.upper()
    target = base.upper()
    if source == target:
        return Decimal("1")

    effective = on_date or date.today()
    rate_row = _lookup_rate(db, from_currency=source, to_currency=target, on_date=effective)

    if fetch_live:
        from app.services.finance.fx_live_service import (
            ensure_live_rate,
            live_fx_enabled,
            rate_is_stale_seed_only,
        )

        if live_fx_enabled():
            needs = rate_row is None or rate_is_stale_seed_only(
                db, from_currency=source, to_currency=target, on_date=effective
            )
            if needs:
                try:
                    ensure_live_rate(
                        db, from_currency=source, to_currency=target, on_date=effective
                    )
                    db.flush()
                    rate_row = _lookup_rate(
                        db, from_currency=source, to_currency=target, on_date=effective
                    )
                except Exception:
                    # Keep last known DB rate if live feed is unreachable.
                    pass

    if rate_row is None:
        raise ProTrackValidationError(
            f"No FX rate found for {source} → {target} on or before {effective.isoformat()}"
        )
    return Decimal(str(rate_row.rate))


def locked_inr_per_unit(
    currency_code: str | None,
    quoted_native: Decimal | int | str | None,
    base_inr: Decimal | int | str | None,
    fx_rate: Decimal | int | str | None = None,
) -> Decimal | None:
    """INR per one unit of the transaction currency, from the rate locked on the quote.

    INR needs no conversion. A foreign amount is converted only when the revision
    stored a distinct INR equivalent (INR total ÷ native total), or an explicit
    rate above 1. A missing rate is not treated as 1. Callers multiply a native
    amount by this rate once. They must not also divide by it.
    """
    code = (currency_code or BASE_CURRENCY).upper()
    quoted = Decimal(str(quoted_native or 0))
    base = Decimal(str(base_inr or 0))
    rate = Decimal(str(fx_rate or 0))
    if code == BASE_CURRENCY:
        return Decimal("1")
    if quoted > 0 and base > 0 and base != quoted:
        return base / quoted
    if rate > 1:
        return rate
    return None


def reporting_completeness(excluded_count: int) -> dict:
    """Describe an INR total that omitted documents with no locked rate.

    The omitted documents are not added as zero. The total is complete only when
    every document in the population had a usable rate.
    """
    excluded = int(excluded_count or 0)
    incomplete = excluded > 0
    return {
        "totals_status": "incomplete" if incomplete else "complete",
        "incomplete_reason": "missing_locked_conversion_rate" if incomplete else None,
        "excluded_unconverted_count": excluded,
    }


def locked_inr_amount(
    currency_code: str | None,
    quoted_native: Decimal | int | str | None,
    base_inr: Decimal | int | str | None,
    fx_rate: Decimal | int | str | None = None,
) -> Decimal | None:
    """Reporting-currency amount for one transaction, or None when it cannot be converted."""
    rate = locked_inr_per_unit(currency_code, quoted_native, base_inr, fx_rate)
    if rate is None:
        return None
    base = Decimal(str(base_inr or 0)).quantize(Decimal("0.01"))
    quoted = Decimal(str(quoted_native or 0)).quantize(Decimal("0.01"))
    code = (currency_code or BASE_CURRENCY).upper()
    if base > 0 and (code == BASE_CURRENCY or base != quoted):
        return base
    return (quoted * rate).quantize(Decimal("0.01"))


def to_base_amount(
    db: Session,
    *,
    amount: Decimal,
    currency_code: str,
    on_date: date | None = None,
) -> tuple[Decimal, Decimal, date]:
    """Convert ``amount`` to base currency and return (base_amount, locked_rate, fx_date).

    ``fx_date`` is the posting date used for lookup (quote date, purchase date, etc.).
    The rate is snapshotted by the caller onto the money row and must not be recomputed later.
    """
    fx_date = on_date or date.today()
    rate = resolve_fx_rate(db, from_currency=currency_code, on_date=fx_date)
    base_amount = (Decimal(str(amount)) * rate).quantize(Decimal("0.01"))
    return base_amount, rate, fx_date
