# ProTrack Gate 2.12 — Revised remediation scope

Date: 2 December 2026. Scope for owner review only. Nothing in the repository was staged or edited except this report. The candidate remains `53bfc42598d9a72c812c661d0b404ff41ac029c0` on `rca/shared-regression-recovery`. The index is empty.

This document does not approve an implementation, a stage, or a commit.

## 1. Proposed scope

### Include, if the owner accepts the committed tests as the contract

1. Finance: `quote_ledger_inr` returns `None` instead of `0.00` when no locked conversion exists, and totals that add those amounts skip `None`.
2. Customers: the default customer list is active-only, and `is_active=false` or `include_inactive=true` still returns inactive rows.
3. Customer deletion: a sales profile or a finance quote makes `can_delete` false and `DELETE` returns HTTP 422 before the row is removed.

### Separate review, not part of the include list

4. The generic HTTP 409 handler in `build_crud_router`.
5. `app/api/v1/router_factory.py` as a whole, because it also contains item 4.
6. `frontend/src/pages/admin/CustomersPage.tsx` as a whole, because it also contains the sales header.
7. The sales-portfolio active-only query.
8. Delete blockers other than a sales profile and a quote, which sit in the same unstaged function.
9. Finance status labels and finance panels that are not required to make `awarded_inr` `None`.

### Defer

- Sales-header changes.
- Any other unstaged finance, customer, or delete behavior not named above.
- Bytecode, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`, and `sync.ffs_db`.

## 2. Finance include

### Files and functions

| File | Function | Required for the failing assertion |
|---|---|---|
| `app/services/finance/fy_turnover_service.py` | `quote_ledger_inr` | Yes. The early return changes `awarded_inr` and `outstanding_inr` from `Decimal("0.00")` to `None` and sets `totals_status` to `incomplete`. |
| `app/services/finance/fy_turnover_service.py` | `build_fy_turnover_control` | Yes, as a companion. It adds `outstanding_inr` and must skip `None`. |
| `app/services/management/business.py` | `QuoteLedger`, `load_ledgers`, `build_business` | Yes, as a companion. Summing a `None` award or outstanding value would raise. Excluded quotes are dropped from the cockpit sums. |

The customer-summary path used by the test already returns `None` and `totals_status: incomplete` on `53bfc42`. The clean failure is only the ledger.

Not required for that assertion, and not in the include list:

- `app/services/finance/dashboard_service.py` `_quote_billing_summary` adds `totals_status` and `incomplete_reason` only.
- `app/services/finance/receivables_service.py` `build_receivables_aging` does the same.
- `FinanceFyTurnoverSection.tsx`, `FinanceOverviewPanel.tsx`, and `FinanceQuotesPanel.tsx` display the incomplete state.

### Existing test

`tests/test_finance_currency_rollup.py::test_customer_and_project_summaries_use_locked_inr`

It requires `quote_ledger_inr(...)["awarded_inr"] is None` and `outstanding_inr is None` for the quote with no locked rate. Locked USD, INR, and EUR amounts stay numeric. The converted total skips `None`.

### Missing tests

No test in that function calls `build_business` or `build_fy_turnover_control`. The companion sum changes are untested except by the type contract of the ledger. A later gate should run the currency-rollup module and at least one cockpit or FY turnover case that includes an unconverted quote.

### Separation

`fy_turnover_service.py` and `management/business.py` contain only this conversion behavior in the unstaged diff. They can be staged as whole files without taking the customer or delete work.

The dashboard, receivables, and finance-panel files are separable and should stay out until the owner asks for the display labels.

### API contract

`quote_ledger_inr` may return `null` for `awarded_inr` and `outstanding_inr`. It adds `totals_status` and `incomplete_reason` on the excluded ledger. Callers that add those fields must tolerate `null`. Zero remains a real converted amount.

### Regression risk

A caller outside the two updated sums that still does `outstanding += ledger["outstanding_inr"]` will fail. The only `quote_ledger_inr` callers found are `build_fy_turnover_control` and `load_ledgers`. Screens that render the ledger as a number need a null check; that is why the finance panels are listed for a later display decision, not as part of this include.

## 3. Customer-list include

### Files and functions

| File | What is required | Separable now |
|---|---|---|
| `app/crud/customer.py` | `CRUDCustomer._apply_filters` | Yes. The unstaged diff is only the active-only default. |
| `app/api/v1/router_factory.py` | `CustomerFilters.include_inactive` | The hunk is separate. The file is not separable as a whole. |
| `frontend/src/pages/admin/CustomersPage.tsx` | `accountState`, the `is_active=false` query, and the Accounts control | Those hunks are separate from the sales header. The file is not separable as a whole. |

`list_records` already drops `None` from `model_dump()`, so a missing `is_active` is not treated as false. `include_inactive` defaults to false and is kept. Explicit `is_active` wins. Search and pagination run on the filtered query.

### Existing test

`tests/test_customer_lifecycle.py::test_archive_leaves_the_default_list_and_stays_searchable`

It checks the default search hides the archived row, `is_active=false` finds it, restore shows it again, and `include_inactive=true` is accepted after delete.

### Missing tests

No browser or component test covers the Accounts control. No test covers the sales portfolio. Pagination of a mixed active/archived page is covered only by the one search in the lifecycle test.

### Separation

`customer.py` can be staged alone and fixes the default list. The lifecycle test also sends `include_inactive=true`. That parameter is not on the committed `CustomerFilters` model, so the test needs the one field in `router_factory.py` as well.

`git diff` shows three separate hunks in `router_factory.py`:

- the `IntegrityError` import
- `include_inactive` on `CustomerFilters`
- the 409 `try/except` in `build_crud_router`

A later gate can stage only the `include_inactive` hunk and leave the import and the 409 hunk unstaged. That does not require editing the working tree. Staging the whole file would also take the deferred 409 handler.

`CustomersPage.tsx` has separate hunks for the sales-header import, the header element, `accountState`, the query parameter, its dependency, and the Accounts control. A later gate can stage only the account-state hunks. The page is not required for the API test. It is required if archived customers must remain reachable in the screen after the API default changes. Without that control, the API still honors `is_active=false`, but the screen has no Archived choice.

### Not included

`app/services/sales_allocation_service.py` `portfolio` limits the allocation list to active customers. That is a second list, not the customer API. Leave it for a separate decision.

### API contract

`GET /api/v1/customers` without `is_active` or `include_inactive` returns active rows only. `include_inactive=true` is a new query parameter. `is_active=true` and `is_active=false` stay valid. Permissions are unchanged.

### Regression risk

Any client that omitted `is_active` and expected archived rows will stop seeing them. Search does not override the default. The portfolio change, if taken later, hides inactive accounts there too, including accounts with an open follow-up.

## 4. Customer-delete include

### Files and functions

| File | Function | What the test needs |
|---|---|---|
| `app/services/master_data_delete_service.py` | `check_customer_delete` | Blockers whose text contains “sales profile” and “finance quote”, so `can_delete` is false |
| same file | `ensure_can_delete` | Already committed. It raises before `crud.delete` when `can_delete` is false. The factory turns that into HTTP 422 |

The unstaged `check_customer_delete` addition is one 75-line hunk. It also counts end-customer projects, child customers, sales contacts, activities, notes, contact notes, and bulk-change rows. Those are not what the failing test asserts.

### Existing test

`tests/test_customer_lifecycle.py::test_delete_is_blocked_when_a_sales_profile_or_quote_exists`

It requires `can_delete` false, a “sales profile” blocker, HTTP 422 on `DELETE` with “sales profile” in the body, the row still present, and the same `can_delete` false result for a finance quote.

The earlier test in the same file deletes a customer that has no such links and expects HTTP 204. That guards the case with no blockers.

### Missing tests

There is no assertion for the extra blockers in that hunk. There is no test that a foreign key missed by the checker returns 409. The frontend `DeleteRecordDialog` already hides the button when `can_delete` is false; no new frontend test is required for the API contract, and a hidden button is not the protection.

### Separation

The 409 handler is a different hunk in `router_factory.py` and is not required. The test expects 422 from `ensure_can_delete`, not 409.

The extra blockers cannot be left unstaged by a normal hunk split. They are inside the same added block as the profile and quote counts. A later gate has two honest choices:

- Accept the whole `check_customer_delete` expansion, including the extra blockers, as one customer-delete change.
- Build a manual index patch that stages only the profile and quote counts and leaves the other new lines unstaged. That is possible without discarding the working tree, and it is not a clean hunk selection.

This assessment does not choose between them and does not edit the file.

### API contract

`GET /api/v1/customers/{id}/delete-check` gains blockers and `can_delete: false` when a sales profile or quote exists. `DELETE` then returns 422 and does not remove the row. Customers with none of the counted links still delete.

### Regression risk

Customers who could previously be deleted despite a sales profile or quote will be refused. If the whole hunk is accepted, the same refusal applies to the extra relationships. The 409 path, if left deferred, does not change. A relationship the checker still omits can still raise a database integrity error.

## 5. Mixed files

| File | Can a later gate take only the include? | What must stay unstaged |
|---|---|---|
| `router_factory.py` | Yes. Stage only the `include_inactive` hunk. | `IntegrityError` import and the 409 handler |
| `CustomersPage.tsx` | Yes, for the API the page is optional. For the screen, stage only the `accountState` hunks. | `SalesWorkspaceHeader` import and element |
| `master_data_delete_service.py` | Not by hunk. Whole function, or a manual patch. | Extra blockers, if the owner refuses them |

No file needs to be rewritten during this gate. Partial staging was not performed.

## 6. Tests required before a later commit

On a tree that contains only the accepted include, and not the deferred 409 handler or the sales header:

- `tests/test_customer_lifecycle.py`
- `tests/test_finance_currency_rollup.py`

If `management/business.py` or `build_fy_turnover_control` is included, add or run a case that sums an unconverted quote and expects it to be omitted rather than counted as zero. That case is not in the current failing test.

Do not delete or weaken these tests.

## 7. Outstanding owner decisions

1. Accept the finance ledger `None` change and the two companion sums.
2. Accept the active-only customer list plus the `include_inactive` field.
3. Accept customer delete blocking for a sales profile and a quote with HTTP 422.
4. Decide whether the other new delete blockers in the same function are included or held with a manual patch.
5. Decide whether the Customers page Accounts control is included with the list change. The sales header stays out.
6. Keep the generic 409 handler deferred unless a separate review accepts it.
7. Keep the sales-portfolio active-only filter deferred unless a separate review accepts it.
8. Keep the finance status-label files and finance panels deferred unless the screens must show the incomplete state in the same commit.

Until those decisions are explicit, do not stage.

## 8. Stop

No implementation, stage, commit, push, merge, or deploy is authorized. The primary working tree and the Gate 2.10 worktree were not modified. This report is unstaged.
