# Finance currency and UI audit

Phase A only. No rates were fetched, no quotes were edited, and no formula was changed.

## Database evidence

Developer `protrack.db`, 1 December 2026:

- Quotes: 0. Revisions: 0. Invoice lines: 0. Payment lines: 0.
- `fx_rates`: 66 rows, 11 each of AED, EUR, GBP, JPY, SGD, and USD to INR.

No customer total on this file can be shown as “USD billed, INR displayed” because there is nothing to bill. The findings below are code paths. They need a finance database that contains foreign quotes before anyone calls a screen total wrong.

Server finance data was not read.

## Conversion source

Two mechanisms exist.

**Write-time, dated table.** `resolve_fx_rate` / `to_base_amount`. Picks `fx_rates` for the currency pair with `effective_date` on or before the posting date. If live FX is enabled and the stored row is missing or a stale seed, it tries to store a new dated row. The caller is supposed to copy `base_amount` and the rate onto the money row. Expenses have `amount` and `base_amount_inr`. Later display must use the stored base amount.

**Read-time, locked on the quote revision.** `locked_inr_per_unit(currency, quoted_revenue, base_quoted_revenue_inr, fx_rate)`.

- INR → 1.
- Foreign → `base_quoted_revenue_inr / quoted_revenue` when both are positive and different.
- Else `fx_rate` when it is greater than 1.
- Else `None`. A missing rate is not 1.

The function comment says the rate is “transaction-currency units per one INR”. The division produces the opposite ratio (INR per native unit). Every caller inspected multiplies a native amount by the returned rate, which matches the division and contradicts the comment. Do not “fix” the formula to match the comment without reversing every caller.

Invoice lines store `amount` only. They do not store a line-level currency or INR amount. Roll-ups treat `amount` as quote currency and multiply by the locked rate. That is one conversion, not two, provided `amount` is native. If a line were ever saved already in INR while the quote currency stayed USD, the multiply would overstate. This audit found no second stored INR column on `QuoteInvoiceLine` that is also multiplied.

## Aggregation by metric

All of these, in `aggregate_customer_financial_summary`, sum `native * rate`, and use 0 when the rate is missing:

| Metric | Native field | INR total |
| --- | --- | --- |
| Awarded | `awarded_amount` | `totals.awarded` |
| Invoiced | `invoiced_amount` | `totals.invoiced` |
| To be invoiced | `remaining_to_invoice` | `totals.to_be_invoiced` |
| Collected | `paid_amount` | `totals.collected` |
| Outstanding | `outstanding_amount` | `totals.outstanding` |
| Closed / waived | `closed_balance_amount` | `totals.closed_waived` |
| Future milestone and ready to invoice | schedule amounts | same `_inr` helper |

The payload sets `reporting_currency` to INR and `conversion_method` to `locked_quote_revision_rate`. It also returns `unconverted_quote_count` and the native awarded amount of each excluded quote. Per-quote rows include both native and `*_inr` fields, and `conversion_available`.

`quote_ledger_inr` (FY turnover and management) does not zero-fill. If the rate is missing it returns empty invoice and payment lists, zero outstanding, zero awarded, and `conversion_excluded: true`. Customer totals and FY turnover therefore disagree on how to treat the same unconverted quote: one hides it inside a sum of zeros, the other flags the quote and also returns zeros.

Outstanding is not overdue. Overdue is `payment_timing_status == OVERDUE` after FIFO payment allocation onto invoice lines. Not-yet-due is a separate aging bucket. Collected is payments, not awarded minus outstanding. Unbilled is remaining to invoice, not outstanding.

## Exchange rate date

Quote roll-up does not re-read `fx_rates` for the invoice date. It reuses the revision lock. That preserves history and ignores later market moves. Expense rows use the posting date at write time. The two policies are intentional and must stay labelled. There is no per-invoice FX date on the customer summary.

If `fetch_live` fails, `resolve_fx_rate` keeps the last database rate or raises if none exists. Quote display does not use that live fetch.

## Incorrect or risky labels

- An INR total that omitted foreign quotes still looks complete unless the UI prints `unconverted_quote_count`. The service provides the count. This audit did not open every Finance card to see if the count is on screen.
- The locked-rate docstring is unsafe for the next editor.
- Customer form default currency is INR (`emptyForm.default_currency_code`). PDF quote extraction often sets USD. Those are different fields. A USD quote on an INR customer is allowed and then depends on the revision lock.
- No double conversion was found in the customer sum or the FY ledger. The risk is omission (counted as zero), not a second multiply.

## UI

Finance is one module (`/finance`) with a very large dashboard page. Filters and exports live there and again on financial reports. Consolidation belongs in the reports proposal. Do not add another currency toggle that recomputes history at today’s rate.

## Reporting

Any report that prints these metrics should call the same two services. A report that sums `quoted_revenue` across currencies without `locked_inr_per_unit` would be a new defect. This audit did not read every report SQL statement. That check belongs at the start of implementation, before changing numbers.

## Proposed corrections

1. Show “INR, N documents excluded (no locked rate)” whenever the count is non-zero. Do not add those natives into the INR sum.
2. Make FY turnover and the customer summary share one exclusion function.
3. Correct the docstring to “INR per one unit of transaction currency”.
4. Do not introduce a new rate table or a manual rate in Sales.
5. Retest on a database that contains USD quotes. This file has none.

## Risks

Changing zeros to exclusions changes dashboards and P&L comparisons. Finance management has to accept the new presentation. Live FX must not rewrite revision locks.

## Priority

Priority 1 for the silent zero and the docstring. No measured wrong invoice total in the database that was opened.
