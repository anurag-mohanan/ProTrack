# Stage 1 finance currency implementation report

Date: 1 December 2026. Environment: developer workspace and isolated pytest database. `protrack.db` and the server at `192.168.20.254` were not modified. Production was not validated.

Status: **PASS**

## Existing problems verified

The locked-rate formula was already INR per one unit of the document currency. The docstring said the reverse. The formula was left as it was, and the docstring now matches it.

A foreign quote with no usable locked rate was omitted from INR sums. Some of those paths still returned `0.00` for the converted amount, so a total could look complete. Invoice and payment lines have no currency of their own; they convert once by multiplying the native line amount by the quote rate. No second conversion was found.

`protrack.db` has 0 quotes, 0 invoice lines, and 0 payment lines. The silent-omission defect is in the calculation path. It cannot be demonstrated on a live total in this file.

## Changes implemented

Unresolved conversion now stays unresolved.

- `locked_inr_per_unit` is unchanged in arithmetic. INR is 1. A foreign quote uses `base_quoted_revenue_inr / quoted_revenue` when both are positive and different. An explicit rate above 1 is used when that equivalent is missing. Zero, negative, and 1:1 foreign rates return `None`. No rate is fetched or invented.
- `_inr` returns `None` instead of `0.00` when the rate is missing. `_sum_inr` adds only resolved amounts.
- `reporting_completeness` sets `totals_status` to `complete` or `incomplete`, `incomplete_reason` to `missing_locked_conversion_rate` when needed, and `excluded_unconverted_count`.
- Customer and project summaries, FY turnover, the finance dashboard quote block, receivables, and the management cockpit all use that locked rate and report the excluded count. An excluded FY ledger now has `awarded_inr` and `outstanding_inr` of `None`, so it cannot be added as zero.
- Original `quoted_revenue`, invoice amounts, payment amounts, currency codes, and stored rates are not rewritten.

Awarded value, invoiced value, cash collected, outstanding receivables, and unbilled awarded value remain separate fields.

## Calculation methodology

Reporting currency is INR (`BASE_CURRENCY`, overridden only by active company finance settings).

For one document:

`converted = native_amount × locked_inr_per_unit`

The rate is the revision's INR equivalent divided by the native total, or the explicit rate above 1. Conversion happens per document before the documents are added. A document with `None` is left out of the numeric total and counted in the incomplete status. The customer summary still lists those quotes in `unconverted_quotes`.

## Currency and rate handling

Supported in tests: INR, USD, and EUR. Any other code uses the same function. Historical dated `fx_rates` remain the write-time source for expenses through `resolve_fx_rate`. Quote reporting does not call that lookup and does not add a new provider.

## Incomplete total handling

The displayed total is the sum of documents that have a locked rate. It is labelled incomplete when one or more documents were left out. The overview KPI and the FY turnover card say the INR total is incomplete and give the excluded count. The customer quote panel says the same and states that original amounts were not counted as zero.

## Services reused

`fx_service`, `customer_financial_service`, `fy_turnover_service`, `dashboard_service`, `receivables_service`, and `management/business.py`. No second calculation engine was added.

## Tests

Pytest, `C:\ProgramData\miniconda3\python.exe`:

- `tests/test_finance_currency_rollup.py`, `tests/test_customer_lifecycle.py`, `tests/test_finance_fy_turnover.py`, `tests/test_finance_kpi_base_inr.py`, `tests/test_receivables_project_description.py`: **13 passed**.
- `tests/test_finance_payment_terms_aging.py`, `tests/test_finance_calc_correctness.py`, `tests/test_finance_revenue_visibility.py`, `tests/test_finance_awarded_quote_status.py`, `tests/test_finance_kpi_breakdown.py`: **30 passed**.

The rollup test covers INR, USD, EUR, a locked rate, a 1:1 foreign rate, a zero rate, a negative rate, mixed aggregation, an incomplete total, original native amounts, and one conversion of invoice and payment lines.

## Reconciliation

Isolated test quote, not `protrack.db`:

| Document | Native | Currency | Converted INR | Treatment |
| --- | --- | --- | --- | --- |
| USD quote | 390.00 | USD | 32,565.00 awarded | Locked revision rate, one multiply |
| USD invoice | 100.00 | USD | 8,350.00 | Same rate |
| USD payment | 40.00 | USD | 3,340.00 | Same rate |
| USD outstanding | 60.00 | USD | 5,010.00 | Invoice minus payment |
| USD still to invoice | 290.00 | USD | 24,215.00 | Awarded minus invoiced |
| INR quote | 200.00 | INR | 200.00 | Rate 1 |
| EUR quote | 10.00 | EUR | 900.00 | Locked revision rate |
| Broken USD quote | 50.00 | USD | not converted | `awarded_inr` is `None`; total status `incomplete` |

The customer awarded total equals the sum of the non-null `awarded_inr` values. The USD quote row still stores awarded `390.00` USD. No developer-database or production total was reconciled, because this `protrack.db` has no quotes and the server was not read.

## Remaining risks

The API process already listening on port 8000 was not reloaded, and the IIS frontend was not published. A user on the current server build will not see this correction until that build is deployed. Screens were not clicked: the local browser was on the login page, and no credentials were used.

## Result

**PASS** for the calculation, the incomplete-total contract, and the tests above. Live and production totals were not validated.
