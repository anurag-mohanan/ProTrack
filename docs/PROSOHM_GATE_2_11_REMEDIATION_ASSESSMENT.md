# ProTrack Gate 2.11 — Regression remediation assessment

Date: 2 December 2026. Read-only. No fix was applied, and nothing was staged.

## 1. Executive summary

The three clean-tree failures are committed tests running against committed code that does not yet implement the behavior those tests require. The unstaged primary-tree edits do implement that behavior. Gate 2.9R passed because pytest imported those unstaged edits.

The fixes are technically clear and they match the tests. They are the same changes previously deferred as Groups E, F, and D. That earlier deferral is not authorization to include them. Two of the edits sit in `router_factory.py` together, so that file cannot be taken for one failure without the other.

Verdict: **PARTIAL**. The path is understood. Inclusion is still an owner decision, and one file mixes two groups.

## 2. Candidate baseline

| Checkout | HEAD | Index |
|---|---|---|
| Primary `rca/shared-regression-recovery` | `53bfc42598d9a72c812c661d0b404ff41ac029c0` | Empty |
| Gate 2.10 worktree `C:\Users\anumoh\AppData\Local\Temp\protrack-gate210-53bfc42` | `53bfc42598d9a72c812c661d0b404ff41ac029c0` | Not used |

The primary working tree still has the unstaged Group D, E, and F files, `CustomersPage.tsx`, and the excluded artifacts. The worktree still has the incidental generated-file edits left by Gate 2.10. Neither checkout was modified by this assessment.

## 3. Failure-by-failure investigation

### Failure 1 — archived customers on the default list

Test: `tests/test_customer_lifecycle.py::test_archive_leaves_the_default_list_and_stays_searchable`.

On the clean commit the archived customer remains in `GET /api/v1/customers?search=ARCH-LIFE`. The assertion at line 37 fails.

Committed `CRUDCustomer._apply_filters` returns the query unchanged when there is no `is_active` filter, so inactive rows stay in the list. The unstaged function defaults to `Customer.is_active IS true` when `is_active` is absent and `include_inactive` is not true. An explicit `is_active=false` still returns archived rows. `include_inactive=true` returns both.

The list endpoint builds filters with `model_dump()` and drops `None`. `is_active` is therefore present only when the client sends it. `include_inactive` defaults to false and is kept, so the default list is active-only. Search, country, and the sales filters still apply after that predicate. Pagination runs on the filtered statement.

The same test later requests `is_active=false` and `include_inactive=true`. Both remain supported. The unstaged `CustomerFilters` model adds `include_inactive`. Without that field, FastAPI would reject the query parameter the test sends after a successful archive check.

`CustomersPage.tsx` defaults `accountState` to `active` and sends `is_active=false` only for Archived. It does not send `include_inactive`. Once the backend default is active-only, the existing Active label matches the API, and the Archived option is how the screen reaches inactive rows. Permissions on the route are unchanged.

`sales_allocation_service.portfolio` also limits itself to active customers. That is the same default, and it is not what this test calls. Archived accounts would disappear from the portfolio until they are restored.

### Failure 2 — `can_delete` stays true

Test: `tests/test_customer_lifecycle.py::test_delete_is_blocked_when_a_sales_profile_or_quote_exists`.

The clean commit returns `can_delete: true` from `GET /api/v1/customers/{id}/delete-check` when a sales profile exists. The assertion at line 78 fails. The quote half of the test, line 116, expects `can_delete` false and a blocker containing “finance quote”.

Committed `check_customer_delete` counts projects, contacts, project templates, and timesheet entries. It does not count a sales profile or a quote. `ensure_can_delete` raises only when `can_delete` is false, and the factory turns that into HTTP 422. A true result proceeds to `crud.delete`.

The unstaged checker adds blockers for end-customer projects, child customers, a sales profile, sales contacts, activities, notes, contact notes, bulk-change rows, and finance quotes. A sales-profile blocker contains the words “sales profile”. A quote blocker contains “finance quote”. `can_delete` becomes false, and `DELETE` then raises HTTP 422 through `ensure_can_delete` before any row is removed. That is the status the test expects (`422`, and the response text contains “sales profile”). It is not the HTTP 409 path.

`DeleteRecordDialog` already hides the confirm action when `can_delete` is false. That is display only. The protection is `ensure_can_delete` on the delete route.

The unstaged `router_factory.py` also catches `IntegrityError` and returns HTTP 409 with “Archive it instead.” That runs only if the checker allowed the delete and the database then rejected it. It does not change `can_delete`. It applies to every factory-built delete, not only customers. It is a backstop for a foreign key the checker does not name. It is not the fix for this test. Relationships the checker still does not name can still reach that backstop, or a 500 if the backstop is left out.

### Failure 3 — `awarded_inr` is zero

Test: `tests/test_finance_currency_rollup.py::test_customer_and_project_summaries_use_locked_inr`, line 169.

`quote_ledger_inr` is called for a USD quote whose revision rate was overwritten so no locked conversion remains. The clean function already sets `conversion_excluded: true` and then returns `awarded_inr` and `outstanding_inr` as `Decimal("0.00")`. The test requires both amounts to be `None`, plus `totals_status: incomplete`. The rerun failed on `awarded_inr is None`.

Earlier assertions in the same test, including the customer-summary row `awarded_inr is None` and `totals_status == "incomplete"`, were already true on the clean commit. The summary path and the ledger path disagree. The unstaged ledger returns `None` for both amounts and adds `totals_status` and `incomplete_reason` when `fx is None`. Locked quotes are unchanged: INR stays the face amount, and USD/EUR still use the locked rate. The test’s converted totals skip `None` and do not add the excluded quote.

`build_fy_turnover_control` on the commit adds `ledger["outstanding_inr"]` unconditionally. After the ledger returns `None`, that addition must skip `None`, which the unstaged function does. `management/business.py` builds `QuoteLedger` from the same dictionary and sums `awarded` and `outstanding`. The unstaged code records `conversion_excluded`, drops those quotes from the cockpit sums, and skips `None`. Without that companion change, a `None` ledger crashes the cockpit sum. `dashboard_service.py` and `receivables_service.py` only add `totals_status` and `incomplete_reason` beside counts the commit already exposes. They are the same rule, and they are not the line that failed.

Zero remains a real converted amount. `None` means the rate is missing and the quote is excluded. Adding zero would make an incomplete total look complete.

## 4. Committed versus unstaged implementation comparison

| Behavior | Commit `53bfc42` | Unstaged primary tree |
|---|---|---|
| Default customer list | All customers | Active only, unless `is_active` or `include_inactive` is set |
| Archived lookup | `is_active=false` if the client sends it | Same, and `include_inactive=true` keeps both |
| Sales profile or quote on delete-check | `can_delete` true | Blocker text, `can_delete` false, delete returns 422 |
| Missing locked rate in `quote_ledger_inr` | Excluded flag, amounts `0.00` | Excluded flag, amounts `None`, status `incomplete` |
| Cockpit and FY sums | Add the ledger amounts as decimals | Skip excluded quotes and `None` amounts |

## 5. Exact affected files

Failure 1:

- `app/crud/customer.py`
- `app/api/v1/router_factory.py` (`include_inactive` on `CustomerFilters` only)
- `frontend/src/pages/admin/CustomersPage.tsx` (Active/Archived control)
- `app/services/sales_allocation_service.py` (portfolio list; not required by the failing test)

Failure 2:

- `app/services/master_data_delete_service.py`
- `app/api/v1/router_factory.py` (the `IntegrityError` handler; not what the test asserts)

Failure 3:

- `app/services/finance/fy_turnover_service.py`
- `app/services/management/business.py`
- `app/services/finance/dashboard_service.py` (status fields only)
- `app/services/finance/receivables_service.py` (status fields only)
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`
- `frontend/src/components/finance/FinanceOverviewPanel.tsx`
- `frontend/src/components/finance/FinanceQuotesPanel.tsx`

The three finance panels were not re-read as the cause of the numeric failure. They are the screens that describe an incomplete total.

## 6. Behavioral correctness assessment

The unstaged customer filter matches the test: hide archived rows by default, keep an explicit archived query, and keep search on the filtered set. `model_dump()` dropping `None` avoids treating a missing `is_active` as false.

The unstaged delete checker matches the test for a sales profile and a quote, and the existing `ensure_can_delete` path is the enforcement. A disabled button is not sufficient. The 409 handler is a separate, wider safety net. It is not required for these two assertions, and it changes every factory delete.

The unstaged ledger matches the test and matches the summary the commit already returns for the same missing rate. `None` is the right signal. Zero would be counted. The FY and cockpit sums have to ignore `None` in the same change, or those reports break.

## 7. Dependencies and separation risks

`router_factory.py` contains both the Group E `include_inactive` field and the Group F 409 handler. Staging the whole file takes both. Splitting the file is required if only one of those decisions is accepted.

Failure 1 needs `customer.py` and the `include_inactive` field together. The Customers page is the screen control for the archived list. The portfolio filter is consistent and separable.

Failure 2 needs `master_data_delete_service.py`. It does not need the 409 handler to satisfy the test.

Failure 3 needs `quote_ledger_inr` and the `None`-safe sums in `fy_turnover_service.py` and `management/business.py` together. The dashboard and receivables status lines can travel with that group. They do not fix the failing assertion by themselves.

`CustomersPage.tsx` still also adds `SalesWorkspaceHeader`, which is the navigation change held back in Gate 2.7. The account filter and the header are in the same unstaged diff.

## 8. Regression risks

- Callers that omit `is_active` will stop seeing archived customers. Search does not override that. Restoring `is_active=true` or sending `include_inactive=true` brings them back.
- The sales portfolio will not list inactive customers, including any with an open follow-up.
- Delete of a customer with a sales profile, quote, or the other newly counted rows will 422 instead of deleting. Customers with none of those links still delete, as the lifecycle test does after it restores the archived row.
- The 409 handler, if included, changes the error for every factory entity when a foreign key rejects the delete. It does not cascade and it rolls back.
- Any caller that adds `quote_ledger_inr` amounts without a `None` check will fail once the ledger returns `None`. The two sum sites in this diff are updated. No other `quote_ledger_inr` caller was found.
- Showing `None` or an incomplete status in a screen that assumes a number needs the finance panel edits. Those panels were not executed in this assessment.

## 9. Recommended corrective scope

Do not stage these files from this assessment.

If the owner accepts the committed tests as the contract:

1. Group E: `app/crud/customer.py`, the `include_inactive` field, and the Customers page account control. Decide separately whether the portfolio active-only list belongs with them.
2. Group F: `app/services/master_data_delete_service.py`. Decide separately whether the factory-wide 409 backstop belongs with it. It is not the test’s expected response.
3. Group D: `fy_turnover_service.py` and `management/business.py` together, with the status fields and finance panels if the incomplete total is to be visible.

`router_factory.py` and `CustomersPage.tsx` need a split before a partial acceptance. This gate does not perform that split.

## 10. Required tests

Before any later inclusion, on a tree that contains only the accepted edits:

- `tests/test_customer_lifecycle.py`
- `tests/test_finance_currency_rollup.py::test_customer_and_project_summaries_use_locked_inr`

The Gate 2.10 clean suite is the evidence that these three fail on `53bfc42`. Gate 2.9R is the evidence that the dirty tree passes them. Neither result was re-run here.

## 11. Owner decisions required

| Group | Previous decision | What the clean suite shows | Decision still required |
|---|---|---|---|
| E Archived customers | Deferred | The committed test requires the default hide and an explicit archived query | Include, or change the committed test |
| F Delete protection | Deferred | The committed test requires `can_delete` false and HTTP 422 for a sales profile or quote | Include the checker. The 409 backstop is a second decision |
| D Missing conversion rate | Deferred | The committed test requires `None`, not `0.00`, on the excluded ledger | Include the ledger and the `None`-safe sums together |

The earlier deferral is not a yes. Leaving the tests as they are on `53bfc42` means the clean candidate stays red on these three tests.

## 12. Proposed next gate

An owner decision on E, F, and D, including whether `router_factory.py` and `CustomersPage.tsx` may be split. Implementation and staging wait for that decision. No push is implied.

## Verdict

**PARTIAL.**

## Safety confirmation

No file other than this report was written. Nothing was staged, committed, reset, or migrated. Both checkouts remain at `53bfc42`. This report is unstaged.
