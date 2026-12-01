# Finance reconciliation report

Status: **PARTIAL**.

The local database cannot reconcile Alliance Innovations. Automated checks reconcile the corrected INR totals to the locked revision rate for quotes created in the test database. No production amount was edited.

## Alliance Innovations / QT-2026-27-053

| Field | Result |
| --- | --- |
| Source record | Not in local `protrack.db` (read-only check: 0 quotes, 9 customers, no Alliance name, no `QT-2026-27-053`) |
| Original amount | Reported by the user as 390 USD. Not stored here. |
| Original currency | USD, from the report. Not stored here. |
| Exchange rate | Not stored here. 36,678.52 / 390 ≈ 94.05 if both reported figures belong to the same revision. |
| Converted amount | Reported quote-row equivalent ≈ 36,678.52 INR. Not stored here. |
| Reporting currency | INR |
| Aggregated amount | Reported customer summary 9,048 INR. Not stored here. 9,048 is not 390 × 94.05, and this code does not compute 9,048 from 390. |
| Difference | Summary versus locked equivalent, as reported. Cause in code: the summary added transaction-currency amounts and the screen labelled the sum INR, while the quote row showed the locked INR equivalent. |
| Root cause | See `docs/FINANCE_CURRENCY_AND_CONVERSION_AUDIT.md`. |
| Correction status | Calculation corrected for every customer and project, not for this quote by name. This database has nothing to rewrite. **BLOCKED** for a numeric match to 9,048 until that environment’s quote, revision, invoices, and payments are available. |

## Test-database reconciliation

Seed rates: USD→INR 83.50, EUR→INR 90.00. One customer, four quotes.

| Record | Original | Currency | Rate | Converted INR | Included in customer awarded total |
| --- | --- | --- | --- | --- | --- |
| USD quote | 390.00 | USD | 83.50 | 32,565.00 | Yes |
| USD invoice line | 100.00 | USD | 83.50, once | 8,350.00 | Yes, as invoiced |
| USD payment line | 40.00 | USD | 83.50, once | 3,340.00 | Yes, as collected |
| USD outstanding | 60.00 | USD | 83.50, once | 5,010.00 | Yes |
| USD still to invoice | 290.00 | USD | 83.50, once | 24,215.00 | Yes |
| INR quote | 200.00 | INR | 1 | 200.00 | Yes |
| EUR quote | 10.00 | EUR | 90.00 | 900.00 | Yes |
| USD quote with base copied from the USD amount and `fx_rate` 1 | 50.00 | USD | none | excluded | No |

Customer awarded total equals the sum of the per-quote `awarded_inr` values. The 50 USD quote remains 50 USD on its own row and is listed under `unconverted_quotes`. Project summary for the USD quote is 32,565 INR awarded, 8,350 invoiced, 3,340 collected, while the quote line still shows 390 USD. `quote_ledger_inr` returns the same 8,350 and 3,340 invoice and payment figures, not 100 and 40, and not 100 × 83.50 × 83.50.

INR awarded-status, financial-year turnover, receivables aging, partial payments, and management cockpit tests still pass (89 tests in the run recorded in the audit).

## Reports and dashboards

| View | Reconciles to |
| --- | --- |
| Customer summary totals | Sum of per-quote locked INR, excluding quotes with no rate |
| Project summary | Same, for that project’s quotes |
| Quote ledger / FY turnover / management business | Invoice and payment lines × the same locked rate, once |
| Dashboard awarded and revenue-by-customer / stream | `locked_inr_amount` on the current revision |
| Receivables buckets | FIFO outstanding in transaction currency, then × locked rate |
| Quote list KPIs | Same rule in the browser, from the list payload |
| ERP INR column | Locked amount, or blank when it cannot be converted |
| Expense USD example already in tests | 100 USD → 8,350 INR stored on the expense; list still returns that base |

## Data correction and migration

None. Historical `quoted_revenue`, invoice amounts, payment amounts, and expense amounts were not updated. No schema change.

## Remaining

- Numeric reconciliation of the 9,048 INR Alliance summary is **BLOCKED** on data that is not in this database.
- Browser confirmation of the customer cards, the exclusion warning, and the quote-list chip was not done.
- Loan, overdraft, and investment balances are INR stores and were not part of this reconciliation.
