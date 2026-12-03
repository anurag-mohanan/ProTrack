# ProTrack Gate 2.16 — Authorized Remediation Commit

One local commit was created. Nothing was pushed, merged, rebased, tagged, deployed, reset, cleaned, stashed, or discarded.

## 1. Pre-commit baseline

Verified immediately before the commit. It matched the Gate 2.15 review.

| Item | Value |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| HEAD | `f9af839f8a9072af2dda601f6256faa2bd1bf897` |
| Ahead / behind | 18 ahead, 0 behind |
| Staged paths | 6 |
| Staged stat | 135 insertions, 12 deletions |
| Index | The six authorized paths only |

The staged diff was the reviewed Gate 2.14 index. It was not rebuilt. No `git add` was run.

## 2. Authorized six-path scope

1. `app/crud/customer.py`
2. `app/services/finance/fy_turnover_service.py`
3. `app/services/management/business.py`
4. `app/services/master_data_delete_service.py`
5. `app/api/v1/router_factory.py` — staged `include_inactive` hunk only
6. `frontend/src/pages/admin/CustomersPage.tsx` — staged Archived control only

## 3. Commit

| Item | Value |
| --- | --- |
| Hash | `562a8bf1592004d22eed1efe5ea819605fb7385a` |
| Subject | Fix customer lifecycle and finance conversion handling |
| Parent | `f9af839f8a9072af2dda601f6256faa2bd1bf897` |
| Paths | The six paths above, all modified |
| Stat | 6 files changed, 135 insertions, 12 deletions |

The commit diff contains `include_inactive` and `accountState`. It does not contain `IntegrityError`, HTTP 409, or `SalesWorkspaceHeader`.

## 4. Post-commit index

The index is empty. `git diff --cached --name-only` printed nothing.

Ahead / behind after the commit: 19 ahead, 0 behind `origin/rca/shared-regression-recovery`.

`test_unconverted_quote_is_omitted_from_fy_and_cockpit_totals` remains in HEAD at `tests/test_finance_currency_rollup.py` line 184. The working-tree deletion of that function was not committed.

## 5. Remaining unstaged changes

These were present before the commit and are still unstaged:

- `app/api/v1/router_factory.py` — generic HTTP 409 handler
- `frontend/src/pages/admin/CustomersPage.tsx` — sales header
- `app/services/sales_allocation_service.py` — portfolio active-only filter
- `app/services/finance/dashboard_service.py`
- `app/services/finance/receivables_service.py`
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`
- `frontend/src/components/finance/FinanceOverviewPanel.tsx`
- `frontend/src/components/finance/FinanceQuotesPanel.tsx`
- `tests/test_finance_currency_rollup.py` — unstaged deletion of the FY/cockpit test
- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`
- `sync.ffs_db`

Untracked, and not in the commit:

- `docs/PROSOHM_GATE_2_14_STAGING_REPORT.md`
- `docs/PROSOHM_GATE_2_15_STAGED_DIFF_REVIEW.md`
- this report

`git status` still lists `tests/test_customer_lifecycle.py`, `tests/test_it_data_import.py`, and the Gate 2.9–2.13 reports as modified. Those entries had no content diff before the commit. They were not staged.

## 6. Exclusions

Not committed:

- `tests/test_finance_currency_rollup.py`
- the HTTP 409 handler
- the sales header
- the sales portfolio filter
- finance status labels and panels
- generated files
- Gate 2.14 and Gate 2.15 reports
- any other unstaged or untracked file

## 7. Recommended next validation gate

Validate `562a8bf1592004d22eed1efe5ea819605fb7385a` in a clean worktree, without the unstaged exclusions and without the working-tree deletion of the FY/cockpit test. Run the customer-lifecycle and finance-currency tests there before any push.

Do not add `tests/test_finance_currency_rollup.py` from this working tree.

## 8. Stop

Local commit only. Not pushed. Not deployed.
