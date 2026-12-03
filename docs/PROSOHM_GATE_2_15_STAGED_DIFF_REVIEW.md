# ProTrack Gate 2.15 — Independent Staged Diff Review

Read-only review of the Gate 2.14 index. No path was staged, unstaged, or edited except this report.

## 1. Baseline

| Item | Value |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| HEAD | `f9af839f8a9072af2dda601f6256faa2bd1bf897` |
| Subject | Enhance Customer Lifecycle Tests and Sales Deletion Logic |
| Parent | `53bfc42598d9a72c812c661d0b404ff41ac029c0` |
| Ahead / behind | 18 ahead, 0 behind |
| Staged paths | 6 |
| Staged stat | 135 insertions, 12 deletions |

The staged baseline matches `docs/PROSOHM_GATE_2_14_STAGING_REPORT.md`. HEAD, branch, path list, and diff stat are the same.

Unstaged content:

- `app/api/v1/router_factory.py` — HTTP 409 handler only
- `frontend/src/pages/admin/CustomersPage.tsx` — sales header only
- `app/services/sales_allocation_service.py` — portfolio active-only filter
- `app/services/finance/dashboard_service.py` and `receivables_service.py` — `totals_status` / `incomplete_reason`
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`, `FinanceOverviewPanel.tsx`, `FinanceQuotesPanel.tsx`
- `tests/test_finance_currency_rollup.py` — deletes `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals`
- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`
- `sync.ffs_db`

Untracked: `docs/PROSOHM_GATE_2_14_STAGING_REPORT.md`.

`git status` also marks `tests/test_customer_lifecycle.py`, `tests/test_it_data_import.py`, and the Gate 2.9–2.13 reports as modified. `git diff` has no content for those paths.

## 2. Six staged paths

| Path | Staged change | In Gate 2.13 scope |
| --- | --- | --- |
| `app/crud/customer.py` | Active-only default; explicit `is_active` wins; `include_inactive` is not a column filter | Yes |
| `app/services/finance/fy_turnover_service.py` | Missing locked rate returns `None` and is skipped in FY totals | Yes |
| `app/services/management/business.py` | Cockpit drops unconverted quotes and does not add `None` | Yes |
| `app/services/master_data_delete_service.py` | Additional customer delete blockers | Yes |
| `app/api/v1/router_factory.py` | `include_inactive: bool = False` on `CustomerFilters` | Yes |
| `frontend/src/pages/admin/CustomersPage.tsx` | Archived account control | Yes |

## 3. Full staged diff review

The complete `git diff --cached` was read. It contains only the six paths above.

### Customer list

`list_records` keeps every filter value that is not `None`. `include_inactive` defaults to `False`, so a normal customer list sends that key. `CRUDCustomer._apply_filters` then:

- returns active-only when `filters` is empty
- applies `Customer.is_active` when `is_active` is present
- otherwise applies active-only unless `include_inactive` is true
- lists `include_inactive` in `_SALES_FILTERS`, so it is not compared to a customer column

`is_active` is also applied again by the generic remaining-field loop. Both comparisons use the same boolean. That is redundant, not a second behavior.

### FY turnover

When `_quote_fx_to_inr` returns `None`, `quote_ledger_inr` returns `outstanding_inr: None`, `awarded_inr: None`, empty invoice and payment lists, `conversion_excluded: true`, and incomplete status. The successful path still returns decimals and `conversion_excluded: false`.

`build_fy_turnover_control` already increments `excluded_unconverted_quotes` and `continue`s before month buckets. The staged change also refuses to add a `None` outstanding amount, and the FY payload gains `totals_status` and `incomplete_reason`. Callers of `quote_ledger_inr` in application code are only this function and `load_ledgers`.

### Cockpit

`QuoteLedger.awarded` and `outstanding` accept `None`. `load_ledgers` copies `conversion_excluded`. `build_business` counts those rows, then drops them before invoices, payments, awarded value, outstanding, and `quotes_in_scope`. Remaining `None` amounts are not summed. The notes string reports the excluded count.

### Customer deletion

`check_customer_delete` still starts with projects, contacts, project templates, and timesheet entries. The staged block adds end-customer projects, child customers, sales profile, sales contacts, sales activities, sales notes, sales contact notes, sales bulk-change items, and finance quotes. If any blocker exists, one archive sentence is appended.

`can_delete` stays `not blockers`. `ensure_can_delete` still raises `ProTrackValidationError`, whose default status is 422. The delete route is still declared HTTP 204. An empty blocker list does not add the archive sentence, so a customer with no linked rows still reaches `crud.delete`.

## 4. Mixed-file boundary verification

### `router_factory.py`

Staged diff is the one `include_inactive` line. The index does not contain `IntegrityError` or HTTP 409.

The working tree still has the import and the `try/except IntegrityError` around `crud.delete`. That handler is unstaged. It is not required by the staged field.

### `CustomersPage.tsx`

Staged hunks are `accountState`, `params.is_active = 'false'` when Archived is selected, the memo dependency, and the Accounts `FormSelect`.

The index does not contain `SalesWorkspaceHeader`. That import and element remain unstaged. The portfolio filter is a separate unstaged change in `app/services/sales_allocation_service.py`, not in this page.

Active sends no `is_active` query. With staged `include_inactive` defaulting to false, the API list is active-only. Archived sends `is_active=false`. `CustomerFilters.is_active` is a boolean, so that query value is false and the explicit `is_active` branch wins over `include_inactive`. There is no staged control that sends `include_inactive=true`. That flag is the API path for a combined list. The page’s Active and Archived choices are mutually exclusive, which matches the control.

### Finance test preservation

`test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals` is present at line 184 of `tests/test_finance_currency_rollup.py` in HEAD `f9af839`.

`git diff --cached` does not touch that file. The staged diff does not delete the test.

The working tree copy of the file does not contain the function. That deletion is unstaged. `git add` of `tests/test_finance_currency_rollup.py` would remove the test. This review did not stage it.

## 5. Functional findings

No staged change falls outside the approved Gate 2.13 behavior.

- Default customer list is active-only for an empty filter dict and for the API default, because `include_inactive` is false and `is_active` is absent.
- `include_inactive=true` without `is_active` does not add the active predicate. The lifecycle test already calls that flag after a delete.
- Explicit `is_active` overrides the default. The Archived control uses that path.
- Linked customers gain the listed blockers. `can_delete` is false, and delete raises 422 through the existing validation handler.
- A customer with no blockers is unchanged: no archive sentence, `can_delete` true, route status 204.
- A missing locked conversion returns `None` rather than `Decimal("0.00")`.
- FY turnover skips those quotes before adding turnover, cash, or outstanding. Cockpit `quotes_in_scope` is the count after that exclusion.
- Successful conversions still return decimal INR amounts. The month buckets, locked-rate path, and existing project, contact, template, and timesheet blockers are unchanged.

Low notes, not scope breaks:

- Any pre-existing blocker now also gets the archive sentence in the 422 detail. Delete is still refused.
- The `quote_ledger_inr` docstring still describes `outstanding_inr` and `awarded_inr` as amounts, and does not mention `None`.

## 6. Excluded changes

Confirmed unstaged, and absent from the staged diff:

- Generic HTTP 409 handler
- Sales header
- Sales portfolio filter
- Finance status labels in dashboard, receivables, and the three finance panels
- `router_factory.cpython-313.pyc`, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`, `sync.ffs_db`
- `docs/PROSOHM_GATE_2_14_STAGING_REPORT.md`

The two mixed files are coherent in the index. Each unstaged hunk sits on top of the staged hunk and is not required to compile or run the staged behavior. `SalesWorkspaceHeader` is not referenced by the staged page. The 409 handler is not referenced by `include_inactive`.

The finance dashboard on HEAD still turns a missing locked amount into `Decimal("0.00")` before summing awarded value. That file is not in this index. After a commit of these six paths, FY and cockpit totals exclude that quote, and the dashboard awarded total can still include zero for it. That split is the excluded dashboard work, not an overlap inside the staged diff.

## 7. Remaining risks

- A later `git add` of `tests/test_finance_currency_rollup.py` would delete the FY/cockpit regression that HEAD already contains.
- This review did not run tests. Gate 2.13 recorded 12 passed, 0 failed, 31.43s, on a temporary SQLite file. That run is not a clean-tree run of `f9af839` plus this index.
- The working tree still contains the excluded edits, so a suite run here would import them.
- Frontend build and Playwright were not run.
- Unstaged finance panels will not show the new FY `totals_status` until those files are in a later, separate change.

## 8. Commit readiness

The index is ready to commit as these six paths only.

Do not add `tests/test_finance_currency_rollup.py`, `router_factory.py` beyond what is already staged, `CustomersPage.tsx` beyond what is already staged, the portfolio filter, finance label files, generated files, or either gate report.

## 9. Verdict

**PASS** — the staged diff is coherent and matches the approved Gate 2.13 scope.

This review does not authorize a commit or a push.
