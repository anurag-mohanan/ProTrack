# Finance currency conversion rules

Reporting currency is **INR**. That is `CompanyFinanceSettings.base_currency`, and the code default in `app/services/finance/fx_service.py` (`BASE_CURRENCY = "INR"`). This corrective build does not add a second reporting-currency setting.

## Original transaction currency

Quotes, invoice lines, and payment lines keep the amount in the quote’s transaction currency (`Quote.currency_code`, `QuoteRevision.quoted_revenue`, `QuoteInvoiceLine.amount`, `QuotePaymentLine.amount`). Expenses keep `Expense.amount` and `Expense.currency_code`.

Those fields are not overwritten with the rupee equivalent.

Status (not invoiced, partially invoiced, over-invoiced, financially closed) is still compared in the transaction currency, so 390 USD is compared with 390 USD of invoices, not with the rupee equivalent.

## Reporting currency

Customer totals, project totals, receivables buckets, the finance dashboard, financial-year turnover, management business figures, sales-plan sync, and the ERP journal’s INR column are INR.

A total is the sum of amounts that have already been converted. Transaction amounts in different currencies are not added together and then labelled INR.

## Exchange-rate methodology

The rate is the one locked on the current quote revision when the quote was saved (`to_base_amount` looks up `FxRate` for `effective_date <=` the quote or expense date and stores `base_quoted_revenue_inr`, `fx_rate`, and `fx_date`). Live rate refresh does not rewrite that snapshot.

`locked_inr_per_unit` in `fx_service.py` is the only readout used by the rollups:

| Transaction currency | Rate used |
| --- | --- |
| INR | 1. No lookup. |
| Any other currency, and the stored INR equivalent is positive and different from the original amount | `base_quoted_revenue_inr / quoted_revenue`. Invoice and payment lines, which are stored in the transaction currency, are multiplied by this rate **once**. |
| Any other currency, stored base equals the original amount or is missing, but `fx_rate` is greater than 1 | That explicit `fx_rate`, once. |
| Any other currency, and neither of the above | No rate. The quote is left out of INR totals. |

The same revision rate is used for awarded value, invoiced value, collections, outstanding, and remaining-to-invoice on that quote. Invoice date, payment date, and award date do not each fetch a new rate. The date on the revision (`fx_date`) is the date that was used when the rate was locked.

Expenses already store `base_amount_inr` at purchase date through `to_base_amount`. Reports read that locked INR amount. They do not fall back to the foreign `amount`.

Seed rates used by tests (phase 27): USD→INR 83.50, EUR→INR 90.00. Production rates are whatever was locked on each revision. Nothing in this change hardcodes a customer, a quote, or a rate.

## Precision

`to_base_amount` stores the INR equivalent at 0.01. Rollups multiply the original amount by the full locked ratio and then quantize that line to 0.01 (paise). The ratio itself is not rounded before the multiplication. Display uses the existing `financeMoney` formatter.

## Missing or invalid rates

A missing rate, a rate of 1 on a non-INR quote, or an INR equivalent that is just a copy of the foreign amount is not treated as a conversion.

Those quotes are omitted from INR totals. The API returns `unconverted_quote_count` and `unconverted_quotes` (customer summary), `excluded_unconverted_quotes` (financial-year turnover), and `conversion_available: false` on the quote row. The quote list shows a warning chip. The customer summary shows a warning under the INR cards. Original amounts stay visible on the quote row in the transaction currency.

Creating a quote or expense in a currency with no rate still raises `ProTrackValidationError` at write time. A later edit that clears the locked rate is what the readout refuses to invent a rate for.

## What is not converted by this rule

Loan principal, overdraft interest, and investment income are stored as INR amounts and are summed as stored. There is no credit-note document type. Salary and fee writes still lock INR through `to_base_amount` at save time; this change does not add a second conversion on read.
