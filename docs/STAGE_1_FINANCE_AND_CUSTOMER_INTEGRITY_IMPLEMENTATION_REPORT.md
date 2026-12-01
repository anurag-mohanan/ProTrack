# Stage 1 finance and customer integrity implementation report

Date: 1 December 2026. Branch: `rca/shared-regression-recovery`.

Finance: **PASS**. Customers: **PASS**. Production was not validated.

## Finance

The reporting currency is INR. A quote converts once at the rate locked on its revision: INR per one unit of the document currency, native amount multiplied by that rate. A missing, zero, negative, or 1:1 foreign rate does not become a rupee and does not become zero. The numeric total includes only resolved documents and is marked `incomplete` with reason `missing_locked_conversion_rate` when any document is left out. Customer summaries, project summaries, FY turnover, the finance dashboard, receivables, and the management cockpit share that rule. Awarded, invoiced, collected, outstanding, and unbilled amounts stay separate. Original amounts and currencies were not overwritten. No exchange-rate provider was added.

Tests: the currency rollup, FY turnover, KPI base, receivables, payment-terms aging, calculation correctness, revenue visibility, awarded-quote status, and KPI breakdown modules passed (13 passed in the first finance-and-customer run, then 30 passed in the finance regression run). The isolated USD 390 quote converts to 32,565.00 INR at its locked rate; the broken USD 50 quote stays 50 USD and is excluded. `protrack.db` has no quotes, so no live total was reconciled.

## Customers

The default customer list is active-only on the server. Archived rows are returned with `is_active=false`. Search uses the same filter. Archive still only sets `is_active=false` and keeps history. Restore sets `is_active=true`.

Delete now also stops for end-customer projects, child customers, a sales profile, sales contacts, activities, notes, contact notes, bulk-change items, and finance quotes. The 422 response names the categories and points to archive. An unexpected foreign-key failure returns 409. Admin delete of a customer with no links still works. Designer delete returns 403. Successful delete still uses `log_record_deleted`.

`tests/test_customer_lifecycle.py` passed inside the 13-test run. Sales allocation, profile, and queue tests passed inside the 10-test run.

## Files changed

- `app/services/finance/fx_service.py`
- `app/services/finance/customer_financial_service.py`
- `app/services/finance/fy_turnover_service.py`
- `app/services/finance/dashboard_service.py`
- `app/services/finance/receivables_service.py`
- `app/services/management/business.py`
- `app/api/v1/router_factory.py`
- `app/crud/customer.py`
- `app/services/master_data_delete_service.py`
- `app/services/sales_allocation_service.py`
- `frontend/src/components/finance/FinanceOverviewPanel.tsx`
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`
- `frontend/src/components/finance/FinanceQuotesPanel.tsx`
- `frontend/src/pages/admin/CustomersPage.tsx`
- `tests/test_finance_currency_rollup.py`
- `tests/test_customer_lifecycle.py`

No database migration was added.

## Tests run

| Command result | What it covered |
| --- | --- |
| 13 passed | Currency rollup, customer lifecycle, FY turnover, KPI base currency, receivables |
| 10 passed | Currency rollup, customer lifecycle, sales allocation, sales profile, sales queues |
| 30 passed | Payment-terms aging, finance calculation correctness, revenue visibility, awarded quote status, KPI breakdown |

## Backup and rollback

No schema change and no write to `protrack.db` were made, so no backup was taken. Rollback is reverting the files above. There is no data migration to undo.

## What was not verified

The local browser was on the login page. The Accounts control and the incomplete-total captions were not clicked. The API already running on port 8000 was not reloaded. The frontend on `192.168.20.254` was not published. The server database was not read.

## Outstanding issues

- Deploy is still required before the running server shows this correction.
- The sales work queue can still show a follow-up on a customer that is later archived.
- Customers without a sales profile, and the open sales exceptions, were left unchanged.
- This developer database cannot show a before-and-after rupee total.

## Recommended next stage

Publish this build only when that deploy is requested. Stage 2 items, including the Projects board, navigation, reports, HR, Sales screens, and dashboard redesign, stay out of this change.

## Result

Finance **PASS**. Customers **PASS**. Both results are from the pytest runs above, on the isolated test database. Production **not validated**.
