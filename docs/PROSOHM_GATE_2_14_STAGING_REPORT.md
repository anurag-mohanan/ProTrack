# ProTrack Gate 2.14 — Selective Remediation Staging

## 1. Baseline

Recorded before any staging in this gate.

| Item | Value |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| HEAD | `f9af839f8a9072af2dda601f6256faa2bd1bf897` |
| Subject | Enhance Customer Lifecycle Tests and Sales Deletion Logic |
| Author | Anurag Mohanan, 2026-12-02 14:28:21 +0530 |
| Parent | `53bfc42598d9a72c812c661d0b404ff41ac029c0` |
| Ahead / behind `origin/rca/shared-regression-recovery` | 18 ahead, 0 behind |
| Index before staging | Empty |

HEAD is not the Gate 2.13 candidate `53bfc42`. The owner commit `f9af839` already contains the Gate 2.13 customer-lifecycle tests, `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals`, and the Gate 2.9 through 2.13 reports. It does not contain the finance, customer-list, or delete-check implementation. This gate staged that remaining implementation against `f9af839`. Nothing was committed, pushed, reset, cleaned, stashed, or discarded.

## 2. Exact staged file list

Six paths. 135 insertions, 12 deletions.

- `app/crud/customer.py`
- `app/services/finance/fy_turnover_service.py`
- `app/services/management/business.py`
- `app/services/master_data_delete_service.py`
- `app/api/v1/router_factory.py` (one hunk)
- `frontend/src/pages/admin/CustomersPage.tsx` (four hunks)

No `git add .` or `git add -A`.

## 3. Approved hunks staged

Whole files, because every change in the file is the approved Gate 2.13 behavior:

- `app/crud/customer.py` — default list is active-only. An explicit `is_active` filter wins. `include_inactive` is recognized and is not applied as a column filter.
- `app/services/finance/fy_turnover_service.py` — `quote_ledger_inr` returns `None` for awarded and outstanding INR when no locked conversion rate exists, with `conversion_excluded` and incomplete status. `build_fy_turnover_control` skips a missing outstanding amount and records `excluded_unconverted_quotes` plus FY `totals_status`.
- `app/services/management/business.py` — ledgers marked `conversion_excluded` are dropped before cockpit totals. `None` amounts are not added. The cockpit note counts excluded quotes.
- `app/services/master_data_delete_service.py` — `check_customer_delete` gains the additional blockers: end-customer projects, child customers, sales profile, sales contacts, sales activities, sales notes, sales contact notes, sales bulk-change items, and finance quotes, plus the archive guidance line. HTTP 422 remains the existing validation response. The HTTP 204 path for a customer with no blockers is unchanged.

Tests were not staged again. They are already in `f9af839`.

## 4. Mixed-file staging details

Hunks were split from the raw `git diff` and applied to the index with `git apply --cached`. Working-tree files were not rewritten.

### `app/api/v1/router_factory.py`

Staged: `include_inactive: bool = False` on `CustomerFilters` only.

Left unstaged: `from sqlalchemy.exc import IntegrityError` and the `try/except IntegrityError` block that returns HTTP 409.

### `frontend/src/pages/admin/CustomersPage.tsx`

Staged:

- `accountState` state, default `'active'`
- `params.is_active = 'false'` only when the control is Archived
- `accountState` in the `listFilters` dependency array
- the Accounts `FormSelect` (Active / Archived)

Left unstaged: `SalesWorkspaceHeader` import and `<SalesWorkspaceHeader />`.

After staging, the unstaged diff of these two files contains only the excluded hunks.

## 5. Unstaged exclusions

Content still unstaged:

- `app/api/v1/router_factory.py` — HTTP 409 handler only
- `frontend/src/pages/admin/CustomersPage.tsx` — sales header only
- `app/services/sales_allocation_service.py` — portfolio active-only filter
- `app/services/finance/dashboard_service.py` and `app/services/finance/receivables_service.py` — finance status labels
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`
- `frontend/src/components/finance/FinanceOverviewPanel.tsx`
- `frontend/src/components/finance/FinanceQuotesPanel.tsx`
- `tests/test_finance_currency_rollup.py` — working tree deletes `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals`. That deletion was not staged. The test remains in HEAD and in the index.
- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`
- `sync.ffs_db`
- this report

`git status` also lists `tests/test_customer_lifecycle.py`, `tests/test_it_data_import.py`, and the Gate 2.9–2.13 reports as modified. `git diff` shows no content change for those paths (line-ending noise only). They were not staged.

`docs/PROSOHM_GATE_2_13_IMPLEMENTATION_REPORT.md` is already inside `f9af839`. It was not staged again.

## 6. Staged diff review

The staged diff was read in full.

- No `IntegrityError`, HTTP 409, or `SalesWorkspaceHeader`.
- No sales portfolio filter, finance panel components, dashboard or receivables label edits.
- No gate reports, `__pycache__`, `health_history.json`, `IT_IMPORT_RESULT.md`, or `sync.ffs_db`.
- No secrets.

`include_inactive` in the factory is the field the customer CRUD reads. The Archived control sends `is_active=false`, which the CRUD treats as an explicit active filter. Those two hunks match.

## 7. Test evidence from Gate 2.13

Not re-run. The primary tree still contains excluded edits, and this gate forbids a full suite here.

Gate 2.13 targeted run, recorded in `docs/PROSOHM_GATE_2_13_IMPLEMENTATION_REPORT.md`:

`python -m pytest tests/test_customer_lifecycle.py tests/test_finance_currency_rollup.py -q --tb=line`

**12 passed, 0 failed, 31.43s, exit 0.** Temporary SQLite file. `PROTRACK_FX_LIVE=0` for that process. `PROTRACK_PHASE4` was not changed. `protrack.db` was not used.

That run included each delete blocker, HTTP 422 for a blocked customer, and `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals`. The unlinked-customer HTTP 204 case is the existing delete test on HEAD, not a new test.

## 8. Remaining validation gaps

- The working tree currently deletes `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals`. The index still has the test from HEAD. Do not `git add` that file unless the deletion is reviewed and rejected.
- `git status` line-ending entries were not content-reviewed beyond an empty `git diff`.
- No new targeted run against the index. A run in this tree would import the excluded 409 handler, portfolio filter, and finance label edits.
- Frontend build and Playwright were not run.
- Full suite remains the Gate 2.10 result on `53bfc42` (3 failures) plus the Gate 2.13 targeted 12 passes. It has not been run on `f9af839` plus this index.

## 9. Recommended next gate

Review this index and authorize one commit of the six staged paths only. Before that commit, decide the unstaged deletion of `test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals`. Leaving it unstaged keeps the test in the commit. Adding the file would remove the test.

Do not stage the 409 handler, sales header, portfolio filter, finance panel labels, generated files, or this report in that commit.

## 10. Verdict

**PASS** — the approved uncommitted implementation is staged, mixed hunks separated, and the excluded edits remain unstaged.

This does not authorize a commit, push, merge, tag, or deploy.
