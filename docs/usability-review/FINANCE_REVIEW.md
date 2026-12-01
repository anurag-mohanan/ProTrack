# Finance review

Phase A audit only. No calculations, rates, or records were changed.

A read-only query of the developer `protrack.db` on 1 December 2026 found **0 quote rows**, **0 revisions**, **0 invoice lines**, and **0 payment lines**. FX reference rows do exist (11 each for USD, EUR, GBP, AED, SGD, and JPY to INR). This review is a calculation-path audit. It does not report a measured wrong total, because this database has no commercial documents to total.

The server database was not opened.

## Screens reviewed

- Finance module route `/finance` and nested `/finance/*` (dashboard, quotes, expenses, plans, and related panels in `FinanceDashboardPage`).
- Customer financial summary service, which feeds customer and sales account figures.
- Receivables and FY turnover services.
- Reports catalog entries under Financial Reports (Profit & Loss, Project Profitability, Budget vs Actual, Revenue Trend).
- Customer form default currency, which defaults to INR in the customer form state.

RFQ and quotation authoring in Zoho are out of scope. ProTrack already stores awarded quotes, invoice lines, and payment lines. That is the commercial ledger this audit covers, not a new quoting system.

## Authoritative sources

| Metric | Source | Display currency |
| --- | --- | --- |
| Awarded value | Current quote revision `quoted_revenue` via `calculate_awarded_quote_financial_status` | Native on the quote; INR in roll-ups |
| Invoiced | Quote invoice lines, or the legacy invoiced flag | Native `QuoteInvoiceLine.amount`; INR after `locked_inr_per_unit` |
| Collected | Quote payment lines, or the legacy paid flag | Same pattern |
| Outstanding | Invoiced minus collected inside the quote status engine | Same pattern |
| Unbilled / to be invoiced | `remaining_to_invoice` on that status | Same pattern |
| Customer totals | `aggregate_customer_financial_summary` | `reporting_currency: INR`, method `locked_quote_revision_rate` |
| FY turnover | `quote_ledger_inr` | INR, excluded entirely when no rate |

Invoice lines do not have their own currency column. They inherit `Quote.currency_code`. Expense rows are different: they store `amount` and `base_amount_inr` at write time through `to_base_amount`.

## Conversion method

`fx_service.locked_inr_per_unit`:

- INR quotes use rate 1.
- A foreign quote converts only when the revision has a base INR amount distinct from the native amount (`base / native`), or an explicit `fx_rate` greater than 1.
- Otherwise the rate is `None`. Missing is not treated as 1.

`aggregate_customer_financial_summary` then does `native * rate`. When the rate is missing, `_inr` contributes **0.00** to awarded, invoiced, collected, outstanding, and to-be-invoiced. The same quotes are listed on `unconverted_quote_count` / `unconverted_quotes`. Headline totals can therefore look like a complete INR figure while silently omitting foreign documents.

`quote_ledger_inr` is stricter for management turnover: `conversion_excluded` is true and invoice/payment lists are empty when the rate is missing. Outstanding in that excluded payload is also 0. Two readers can show “zero” for different reasons: truly zero, or not converted.

`to_base_amount` / `resolve_fx_rate` is the write-time path for expenses and similar rows. It uses dated `fx_rates` (latest row on or before the posting date) and can refresh a stale seed from a live feed when that feed is enabled. Failures keep the last stored rate. Quote roll-ups do **not** call this path at read time. They use the rate locked on the revision. That split is consistent with “do not revalue history”, and inconsistent if a quote was saved without a lock.

## Docstring contradiction

`locked_inr_per_unit` is documented as “transaction-currency units per one INR”. The formula returns `base_inr / quoted_native`, which is INR per native unit. Callers multiply native amounts by that rate, which is the correct direction for the formula. Anyone “correcting” the code to match the docstring would invert the rate and produce a double-style error. The docstring is wrong relative to the arithmetic. No second multiplication was found in `aggregate_customer_financial_summary` or `quote_ledger_inr`.

## What was not found

- No path that adds USD and INR amounts in one sum without a rate. Unconverted foreign amounts are dropped to zero, not added raw. Dropping them is still an integrity problem.
- No evidence in this database of a customer total that shows native USD labelled as INR. There are no quotes here to mis-label. The code does label roll-ups as INR even when part of the population was excluded.
- Payment due versus overdue is a separate aging pass on invoice lines (`payment_timing_status`), after FIFO allocation of payments. It is not the same number as outstanding. The customer payload keeps both. The UI must not use one label for both. This audit did not click through every Finance card.

## UI problems

- Totals say INR. They do not, in the service payload itself, force the screen to say “excludes N quotes with no rate” next to the number. The count is a separate field (`unconverted_quote_count`). Whether every Finance card renders it was not verified screen by screen.
- Customer default currency in the form is INR. Prosohm quote PDF parsing often detects USD. A USD document can be stored as USD and then fall out of INR totals until a distinct INR equivalent or `fx_rate > 1` exists.
- Finance navigation is one sidebar item, which is appropriate. Depth is inside `FinanceDashboardPage` (large single chunk). That is a density and wayfinding problem, not a second finance module.
- Reports for finance also appear in the analytics hub. See the reports proposal. Do not build a third calculator.

## Permission issues

Finance is `MODULE_FINANCIAL_PLANNING`. Report access is a different module. A reports-only user should not need the finance workspace. Whether the hub enforces that per report was not fully traced for every finance report. Flagged for the reports audit, not asserted as a current breach.

## Proposed corrections (not implemented)

1. Keep one conversion: native document currency times the locked INR-per-unit rate. Do not also multiply by a live rate at read time.
2. Stop presenting a single INR total as complete when `unconverted_quote_count > 0`. Show the omission beside the total.
3. Align the `locked_inr_per_unit` docstring with `base / native`.
4. Use the same exclusion rule in the customer summary and in FY turnover. Today one zeroes the row inside a sum and the other drops the quote.
5. Do not add Zoho RFQ or a parallel quote builder.

## Risks

Changing the zero-versus-exclude rule changes historical dashboards. Any fix needs finance sign-off and a before/after on a database that actually contains USD quotes. This developer database cannot supply that test.

## Priority

Priority 1 as a data-integrity defect in the rules, even though this copy of the database cannot demonstrate a wrong rupee amount.

## Dependencies

Quote revision fields `quoted_revenue`, `base_quoted_revenue_inr`, `fx_rate`. Invoice and payment line amounts. Company base currency (default INR).
