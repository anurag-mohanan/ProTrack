# Stage 1 pre-implementation audit

Date: 1 December 2026. Branch: `rca/shared-regression-recovery`.

This record is the inspection made before the Stage 1 code changes. The document itself was written after those changes, from that inspection. No production system was opened.

## Environment identified

This workspace is the developer tree at `c:\Users\anumoh\Documents\Coding\ProTrack`.

The application database is selected by `DATABASE_URL`, defaulting in `app/db/session.py` to `sqlite:///./protrack.db`. No `DATABASE_URL` is set in the workspace `.env`. The file present is `c:\Users\anumoh\Documents\Coding\ProTrack\protrack.db` (10,579,968 bytes).

This is not the IIS host at `192.168.20.254`. That host was not opened, and its database was not read. Automated tests use the isolated database created by `tests/conftest.py`, not `protrack.db`.

A local API was already listening on port 8000 and the Vite app on port 5173. Those processes were not restarted and were not used to change data.

## Database identified

Read-only counts on `protrack.db` before any Stage 1 data operation:

| Item | Count |
| --- | --- |
| Customers | 971 |
| Active customers | 971 |
| Inactive customers | 0 |
| Sales profiles | 457 |
| Quotes | 0 |
| Invoice lines | 0 |
| Payment lines | 0 |
| Stored FX rates | 66 |

There is no financial document population on this database to reconcile. The earlier Phase A finding that this file has no quotes still held.

## Relevant models

- `Quote`, `QuoteRevision`, `QuoteInvoiceLine`, `QuotePaymentLine` in `app/models/finance.py`. Invoice and payment lines store a native amount and inherit the quote currency. They have no separate currency or INR column.
- `FxRate` and `CompanyFinanceSettings`. `fx_service.BASE_CURRENCY` and `get_base_currency` treat INR as the reporting currency unless company settings say otherwise.
- `Customer.is_active` is the archive flag. Sales profile, sales contact, sales activity, sales note, and sales bulk-item rows reference `customers.id`.
- Projects, timesheet entries, engineering contacts, and project templates also reference the customer.

## Relevant APIs

- Finance summaries, FY turnover, receivables, and the finance dashboard read quote revisions and lines. They do not accept a converted amount from the browser.
- `GET /api/v1/customers` is built by `build_crud_router` and `CRUDCustomer._apply_filters`.
- `PATCH /api/v1/customers/{id}` with `is_active=false` is the archive operation.
- `GET /api/v1/customers/{id}/delete-check` and `DELETE /api/v1/customers/{id}` use `check_customer_delete` and `ensure_can_delete`. Delete requires the Admin role.

## Relevant frontend pages

- `FinanceOverviewPanel`, `FinanceFyTurnoverSection`, and `FinanceQuotesPanel`.
- `CustomersPage`, which loads `customersApi.listPaginated` through `listFilters`.

## Relevant services

- `locked_inr_per_unit` and `locked_inr_amount` in `app/services/finance/fx_service.py`.
- `aggregate_customer_financial_summary` and `project_financial_summary`.
- `quote_ledger_inr` and `build_fy_turnover_control`.
- Dashboard quote billing in `dashboard_service.py`.
- Receivables in `receivables_service.py`.
- Management cockpit in `app/services/management/business.py`.
- `check_customer_delete` in `master_data_delete_service.py`.
- Portfolio candidate query in `sales_allocation_service.py`.

## Existing tests

- `tests/test_finance_currency_rollup.py` already covered INR, USD, and EUR quotes, a locked rate, a foreign quote whose stored rate is 1, and the rule that a missing conversion is not treated as one rupee per unit.
- `tests/test_finance_fy_turnover.py` and `tests/test_finance_kpi_base_inr.py` cover turnover and base-currency KPIs.
- Customer list and delete behaviour did not have a dedicated lifecycle test.

## Current implementation state found

Reporting currency is INR. A quote converts at read time with the rate locked on its revision:

- INR returns 1.
- A foreign quote with a positive INR equivalent different from the native amount returns INR total divided by native total.
- Otherwise an explicit rate greater than 1 is used.
- Otherwise the result is `None`.

Callers multiply a native amount by that rate once. The previous docstring described the opposite direction. The formula itself was the INR-per-unit formula. No second multiplication was found on invoice or payment lines.

The defect was completeness, not the multiply. A missing rate was not stored as 1, but several totals still presented a sum that omitted those documents, and some excluded ledgers carried `Decimal("0.00")` rather than an unresolved amount. The customer grid did not send `is_active`, and `CRUDCustomer` did not default to active rows, so an archived customer stayed in the default list. Delete checks covered projects, engineering contacts, templates, and timesheets, and did not cover sales profiles or finance quotes.

## Risks

- Changing a missing rate from a numeric zero to `None` breaks any caller that summed that field blindly.
- A default active-only customer query changes every list that omitted `is_active`.
- Expanding delete checks blocks hard delete for customers that only have a sales profile or a quote. That is the intended safety change.
- This database cannot prove a live rupee total. The server database was not compared.

## Proposed implementation changes

- Keep the existing multiply formula and correct the docstring.
- Return `None` for an unresolved conversion and mark the total incomplete, with the excluded documents identified where the payload already lists them.
- Reuse the existing finance services. Do not add an exchange-rate provider or rewrite stored amounts.
- Default the customer list to `is_active=true`, and keep `is_active=false` as the archived view.
- Extend delete checks to the customer relationships found in the models. Recommend archive when delete is blocked.
- Map an unexpected foreign-key failure on master-data delete to HTTP 409 instead of a database error.

## Backup and rollback

No schema change and no data rewrite were required, so no backup was taken and no customer row was deleted, merged, or archived during the inspection. Rollback of the code change is a revert of the Stage 1 files. There is no data migration to roll back.
