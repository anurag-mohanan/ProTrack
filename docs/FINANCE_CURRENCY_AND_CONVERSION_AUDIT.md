# Finance currency and conversion audit

Status: **PARTIAL**. The calculation defect is fixed and covered by automated tests. The Alliance Innovations numbers cannot be recomputed from the local database, and the Finance screens were not exercised in a browser.

Local `protrack.db` was opened read-only during the audit and was not started as a server and was not written. It has 9 customers and 0 quotes. There is no customer named Alliance Innovations and no quote `QT-2026-27-053`. The reported 9,048 INR total is not a row in this file. No amount was overwritten to force a match.

## Architecture

Official reporting currency is INR (`CompanyFinanceSettings.base_currency`, default `BASE_CURRENCY = "INR"`).

A quote stores:

- `Quote.currency_code` — transaction currency
- `QuoteRevision.quoted_revenue` — original amount
- `QuoteRevision.base_quoted_revenue_inr`, `fx_rate`, `fx_date` — rate locked by `to_base_amount` on the quote date

Invoice lines and payment lines store `amount` in that same transaction currency. They do not have their own currency or rate. Expenses store `amount`, `currency_code`, `base_amount_inr`, `fx_rate`, and `fx_date`.

`to_base_amount` looks up `FxRate` with `effective_date <=` the transaction date. Same currency returns 1. A missing rate raises `ProTrackValidationError`. A later live refresh does not rewrite the locked snapshot.

There is no credit-note type. Financial year is April–March.

## Two calculations that disagreed

**Quote row.** `FinanceQuotesTable` shows `quoted_revenue` in the quote currency and, when that currency is not INR, the stored `base_quoted_revenue_inr` as an approximate rupee value. A 390 USD quote with a locked equivalent near 36,678.52 INR is what that row is built to show (36,678.52 / 390 ≈ 94.05).

**Customer and project summary, before this fix.** `aggregate_customer_financial_summary` and `project_financial_summary` added `awarded_amount`, `invoiced_amount`, `paid_amount`, `outstanding_amount`, and `remaining_to_invoice` from `calculate_awarded_quote_financial_status`. Those fields are transaction-currency amounts from `summarize_quote_cash`. `FinanceQuotesPanel` then formatted the sum with `financeMoney(..., 'INR')`. A single 390 USD quote was therefore shown as 390.00 INR, not as the locked rupee equivalent. Several quotes in different currencies were added as if they were one currency.

**Financial-year ledger, before this fix.** `fy_turnover_service._quote_fx_to_inr` used `base / quoted` when both were positive, including the case where they were equal, and otherwise returned 1. A foreign quote with no real snapshot was counted as if the foreign number were already rupees. Management reporting (`app/services/management/business.py`) and the financial-year turnover control both read `quote_ledger_inr`, so they inherited that fallback. The dashboard quote KPIs used the same fallback (`base / quoted` or 1, and `base if base > 0 else quoted`).

**Quote-list KPIs, before this fix.** The browser reduced `base_quoted_revenue_inr / quoted_revenue` when both were positive, and otherwise added the raw amount into an INR total. A foreign amount with a missing snapshot was mixed into the INR figure. Because `base > 0` was enough, a base that was only a copy of the USD amount was also treated as rupees.

Status classification was already, and remains, in the transaction currency. That part is correct: invoiced versus awarded must not compare a rupee figure with a dollar figure.

## Root cause of the Alliance-style discrepancy

The customer summary added original currency amounts and the screen labelled the total INR. The quote row showed the original amount and the locked INR equivalent. Those are different numbers, so 390 USD on the row cannot agree with a summary that either prints 390 as INR or adds 390 to other currency amounts.

Why the summary might show 9,048 specifically is not in this database. 9,048 / 390 = 23.2, which is not the locked rate implied by 36,678.52 (about 94.05), and 36,678.52 / 9,048 is about 4.05. This code path does not produce 9,048 from 390. The defect that does exist here is the native-amount sum labelled INR. The fix is that general calculation, not a hardcoded Alliance or quote adjustment.

## Conversion inventory

| Surface | Metric | Source | Original currency | Conversion | Reporting currency | Rate source | Location | Issue found | Correction | Validation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Customer financial summary | Awarded, invoiced, to invoice, collected, outstanding, aging | Quote revision + invoice and payment lines | `Quote.currency_code` | Once, locked ratio | INR | Revision snapshot | `customer_financial_service.py` | Summed native amounts, UI labelled INR | `locked_inr_per_unit`; unconverted quotes excluded | `tests/test_finance_currency_rollup.py` |
| Project financial summary | Same five totals | Same | Same | Same | INR | Same | Same | Same native sum | Same | Same test |
| Quote cash status | Status, percentages | Native awarded, invoiced, paid | Transaction | None | Transaction | n/a | `quote_cash_ledger_service.py` | None for status | Left in transaction currency | Existing awarded-status tests |
| Quote list row | Awarded display | `quoted_revenue`, `base_quoted_revenue_inr` | Transaction | Display only | Both | Snapshot | `FinanceQuotesTable.tsx` | Already showed both | Unchanged | Not browser-checked |
| Quote list KPIs | Awarded, invoiced, paid, to invoice, receivable | List payload | Transaction | Once, same rule as the server | INR | Snapshot | `FinanceQuotesPanel.tsx` | Native fallback into INR | `reportingInr`; chip when a quote is excluded | Not browser-checked |
| FY turnover and management | Turnover by invoice date, cash by payment date, outstanding, awarded | `quote_ledger_inr` | Transaction lines | Line amount × locked rate, once | INR | Snapshot | `fy_turnover_service.py` | Silent rate 1 | Exclude when no rate; `excluded_unconverted_quotes` | FY turnover tests plus currency test |
| Dashboard quote KPIs | Awarded, invoiced, remaining, outstanding, paid | Same status engine | Transaction | Once | INR | Snapshot | `dashboard_service.py` | Rate 1 fallback | `locked_inr_per_unit` | Revenue-visibility tests still pass for INR fixtures |
| Dashboard revenue by month, customer, stream | Awarded INR | Revision base | Transaction | Locked INR amount | INR | Snapshot | `dashboard_service.py` | Used base even when it was a copy of a foreign amount | `locked_inr_amount` | INR fixtures unchanged |
| Receivables aging | Outstanding buckets | Invoice lines minus FIFO payments | Transaction | Once | INR | Snapshot | `receivables_service.py` | Native amounts in INR buckets | Converted buckets; timing still uses native amounts | Receivables and aging tests |
| Expenses | Amount and reports | `Expense` | `currency_code` | Locked at purchase | INR | `base_amount_inr` | Write path already correct | CapEx list and ERP export used `base or amount` | `locked_inr_amount`; blank INR column if unknown | Existing USD expense test (100 USD → 8,350 INR) |
| Annual plan from quotes | Quarter sales | Revision | Transaction | Locked INR | INR | Snapshot | `plan_sales_from_quotes_service.py` | Planned the raw base, including a copied foreign amount | `locked_inr_amount`; unconverted quotes count as zero revenue and are skipped | Not a separate new test |
| ERP journal CSV | Invoice and expense INR column | Revision / expense | Transaction column kept | Locked INR | INR column | Snapshot | `erp_export_service.py` | INR column copied the foreign amount when base was missing | Blank when not convertible | Not a separate new test |
| Quote and expense create | Lock base | User amount | Request currency | `to_base_amount` | Stored INR | `FxRate` on the date | `fx_service.py` | Already correct | Reused | KPI base-INR test |
| Salary, fees, budgets | Lock base on write | Those models | Their currency | `to_base_amount` at save | Stored INR | `FxRate` | `finance.py` call sites | Write path already locks | Not given a second read-time conversion | Not re-tested line by line |
| Loans, OD interest, investment income | Cash and P&L | Those tables | Stored as INR amounts | None | INR | n/a | `cash_flow_forecast_service.py`, `monthly_pnl_service.py`, `treasury_service.py` | No foreign-currency columns on these rows | Left as stored | PARTIAL — not a multi-currency store |
| Profitability | Revenue versus estimated cost on the dashboard | Revision base revenue and `base_estimated_cost_inr` | Cost is stored in INR | Revenue now uses the locked amount | INR | Snapshot | `dashboard_service.py` | Revenue could include an unconverted foreign base | Revenue side aligned | No new profitability feature |

## Corrective changes

Shared readout: `locked_inr_per_unit` and `locked_inr_amount` in `app/services/finance/fx_service.py`. Customer summary, project summary, receivables, financial-year ledger, dashboard, plan sync, CapEx amount, and the ERP INR column call that readout. No second finance engine was added. `calculate_awarded_quote_financial_status` is still the status source.

No schema migration. No update to historical amounts. Original `quoted_revenue` and line amounts are unchanged.

Customer and project quote rows now include the transaction amount and `awarded_inr` / `invoiced_inr` / `paid_inr` / `outstanding_inr` when a rate exists. Totals are INR. `reporting_currency` is `INR`.

## What was not fully inspected

- The Finance UI was not clicked through in a browser. The customer cards and quote KPIs were read and updated in code.
- Alliance Innovations and `QT-2026-27-053` are not in this database, so the 9,048 figure was not reconciled to a stored row.
- Credit notes do not exist in the models.
- Loan, overdraft, and investment rows have no foreign-currency amount to convert.
- Individual chart components were not each opened; they read the dashboard and turnover services that now share the locked-rate rule.

## Tests

`python -m pytest` on the currency rollup test plus KPI base-INR, payment-terms aging, receivables project description, partial payments, FY turnover, awarded-quote status, management cockpit, quote hours, payment schedules, and forecasting: **89 passed**.

The currency test checks INR (rate 1), USD at the seed rate 83.50, EUR at the seed rate 90.00, a USD quote whose stored base is a copy of the USD amount and whose rate is 1 (excluded, not added as rupees), one partial invoice and one partial payment converted once, and that the customer total equals the sum of the per-quote INR amounts.
