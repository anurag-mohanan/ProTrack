# ProTrack Gate 2.7 — Approved scope staging

Date: 1 December 2026. This gate stages the owner-approved groups only. It does not create a commit, and it does not authorize one.

## 1. Executive summary

HEAD is still `2ec0c5d`, 15 commits ahead and 0 behind `origin/rca/shared-regression-recovery`. That matches Gate 2.6, so staging was allowed to proceed.

Thirty-six paths are staged: the lab-migration tests, the remaining regression fixes and tests, the navigation group except one overlapping page, and the remaining release notes. Groups D, E, and F are still unstaged. The four excluded artifacts are still unstaged. Nothing was reset, cleaned, stashed, discarded, committed, or pushed.

`frontend/src/pages/admin/CustomersPage.tsx` was left unstaged. Its diff adds the sales workspace header and also adds the Active/Archived account control. That control is the screen side of the deferred inactive-customer behavior, and the two edits are in the same file. A partial stage was not attempted.

Verdict: **PARTIAL**. The staged diff is ready for review. It is not a complete staging of every file Gate 2.6 listed under Group G, because of that one overlap.

## 2. Gate 2.7 verdict

**PARTIAL.**

A PASS would require every approved file to be staged with no unresolved dependency. `CustomersPage.tsx` remains an unresolved overlap. The rest of the approved scope is staged and was checked against the index, not only against `git status`.

This verdict does not authorize a commit.

## 3. Branch and HEAD

| Item | Value |
|---|---|
| Branch | `rca/shared-regression-recovery` |
| HEAD | `2ec0c5dc66bad79db536bb5c8fca15d32c3d397d` |
| Subject | Refactor Navigation and Permissions for Analytics and HR Sections |
| Author | Anurag Mohanan |
| Upstream | `origin/rca/shared-regression-recovery` |
| Ahead / behind | 15 / 0 |

HEAD matches the Gate 2.6 baseline. No existing commit was amended.

## 4. Upstream status

The branch tracks `origin/rca/shared-regression-recovery`. It is 15 commits ahead and 0 behind. Nothing was fetched, pulled, or pushed in this gate.

## 5. Working-tree status

Before staging, the index was empty. After staging, the index holds the 36 paths in section 7. The working tree still contains the deferred groups, the exclusions, `CustomersPage.tsx`, and this report. There are no staged deletions and no staged renames. Four staged paths are new files (`A` in `git diff --cached --name-status`).

## 6. Approved owner decisions applied

| Group | Owner decision | What this gate did |
|---|---|---|
| A Lab-migration safety | INCLUDE | Staged all four remaining test files. |
| B Regression fixes | INCLUDE | Staged `system.py`, `it_data_import_service.py`, and the six regression test modules. |
| C Docs and environment examples | INCLUDE after code | Staged the four documentation paths after the code paths. |
| D Finance totals | DEFER | Left unstaged. |
| E Inactive customers | DEFER | Left `customer.py` and `sales_allocation_service.py` unstaged. Held `CustomersPage.tsx` because it also contains this behavior. |
| F Delete conflict handling | DEFER | Left unstaged. |
| G Navigation | INCLUDE | Staged the group, including `App.tsx` with `AnalyticsRoute.tsx`, except `CustomersPage.tsx`. |
| Exclusions | EXCLUDE | Left unstaged. Not deleted. `.gitignore` was not changed. |

## 7. Exact staged file list by group

Staged diff: 36 files, 599 insertions, 50 deletions.

### Group A

- `tests/test_pg_rls_coverage.py` (modified)
- `tests/test_pg_rls_runtime.py` (modified)
- `tests/test_sqlite_pg_loader.py` (modified)
- `tests/test_phase4_lab_guard.py` (added)

The three modified tests now skip unless `PROTRACK_PHASE4` is exactly `migrate-lab` and the URL is a loopback lab database in the allowlist. The loader calls `assert_lab_target` before `create_engine`. The new guard tests monkeypatch `create_engine` so a missing flag, the value `1`, a non-loopback host, and a database name outside the allowlist never open a connection.

### Group B

- `app/api/v1/system.py` (modified)
- `app/services/it_data_import_service.py` (modified)
- `tests/test_connected_protrack_wave45.py` (modified)
- `tests/test_finance_quote_pdf_import.py` (modified)
- `tests/test_finance_wave1_closeout.py` (modified)
- `tests/test_prosohm_quote_pdf_import.py` (modified)
- `tests/test_fixed_resource_overhead.py` (modified)
- `tests/test_historical_timesheet_import.py` (modified)

`it_data_import_service.py` passes `allow_model_without_make=True` at both import `create_asset` call sites. That is the call the previous report said was still missing on HEAD, so `IT - 001` stays rejected until this file is committed. It is staged. Interactive create is unchanged because this flag is only set on those two import calls.

`system.py` reports `is_internal_release()` instead of a hardcoded `True`. The security-policy route is otherwise unchanged.

The test edits keep the original expectations and point them at the current contracts: raw-text extraction, ISO quote dates, due-date aging buckets, month-award gross profit, and a still-required skipped duplicate week.

### Group G

Staged together:

- `frontend/src/App.tsx`
- `frontend/src/routes/AnalyticsRoute.tsx`
- `frontend/src/components/layout/AdminSidebar.tsx`
- `frontend/src/pages/EngineeringCalendarPage.tsx`
- `frontend/src/pages/ReportsPage.tsx`
- `frontend/src/pages/HrDashboardPage.tsx`
- `frontend/src/pages/OnboardingPage.tsx`
- `frontend/src/pages/TrainingPage.tsx`
- `frontend/src/pages/ExitProcessPage.tsx`
- `frontend/src/pages/PastEmployeesPage.tsx`
- `frontend/src/pages/HrProcessAuditPage.tsx`
- `frontend/src/pages/admin/SalesContactsPage.tsx`
- `frontend/src/pages/admin/SalesPortfolioPage.tsx`
- `frontend/src/pages/admin/SalesWorkQueuePage.tsx`
- `frontend/src/components/projects/ProjectTable.tsx`
- `frontend/src/components/projects/command-center/ProjectBoardList.tsx`
- `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx`
- `frontend/src/types/Ai.ts`
- `tests/test_planning_board.py`
- `frontend/e2e/resource-planning.spec.ts`

Held, still modified and unstaged:

- `frontend/src/pages/admin/CustomersPage.tsx`

`App.tsx` wraps `/analytics` in `AnalyticsRoute` and adds `/workforce`. Both route modules exist. `WorkforceHomeRedirect.tsx` is already tracked on HEAD. `AnalyticsRoute.tsx` is staged with `App.tsx`. HEAD already imports `ProjectWorkspaceViewSwitch` from `PlanningBoardPage.tsx` and `ProjectsPage.tsx`; that component is staged so the committed tree can resolve it.

`AnalyticsRoute` allows the hub when the user has `MODULE_REPORTS_ANALYTICS` or `MODULE_REPORTS`, and otherwise redirects to `/dashboard`. It does not add a permission. ReportsPage adds an Analytics link under the same check. HR and sales pages only mount the workspace headers already committed in `2ec0c5d`. The project board and planning-board test add milestone wording and quoted/actual hours labels. The Playwright spec expects the Workforce heading that those headers use.

### Group C

- `frontend/.env.production.example`
- `docs/PROTRACK_GATE_2_5_RELEASE_SCOPE_REVIEW.md`
- `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`
- `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md`

The example only changes `VITE_RELEASE_CANDIDATE` from `RC4` to `RC5`. `VITE_INTERNAL_RELEASE` stays `false`. The two edited reports are the Gate 2.5 banner and the Gate 2.6 status note already reviewed. This Gate 2.7 report is not staged.

## 8. Complete staged diff summary

| Change | Count |
|---|---|
| Modified tracked files | 32 |
| Added files | 4 |
| Deleted files | 0 |
| Renamed files | 0 |

Added files: `tests/test_phase4_lab_guard.py`, `frontend/src/routes/AnalyticsRoute.tsx`, `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx`, `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md`.

The staged diff was read file by file before `git add`. After staging, `git diff --cached --name-only` was checked against the deferred and excluded names. None of those names are in the index. No file was staged with `git add .`, `git add -A`, or `git add --all`.

## 9. Deferred groups and their unstaged status

These remain modified and unstaged. They were not reset, stashed, or reverted.

### Group D

- `app/services/finance/dashboard_service.py`
- `app/services/finance/fy_turnover_service.py`
- `app/services/finance/receivables_service.py`
- `app/services/management/business.py`
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`
- `frontend/src/components/finance/FinanceOverviewPanel.tsx`
- `frontend/src/components/finance/FinanceQuotesPanel.tsx`

### Group E

- `app/crud/customer.py`
- `app/services/sales_allocation_service.py`
- `frontend/src/pages/admin/CustomersPage.tsx` (also contains the Group G header; held for that overlap)

The customer list default and the sales portfolio active-only query are only in the two Python files. The page adds `accountState` defaulting to `active` and sends `is_active=false` only for Archived, plus `SalesWorkspaceHeader`. Staging the page would put the deferred filter control into the index. Leaving the page unstaged keeps the header off the Customers screen until the overlap is split or the owner accepts both edits in that file.

### Group F

- `app/api/v1/router_factory.py`
- `app/services/master_data_delete_service.py`

## 10. Excluded files and their unstaged status

Still modified, unstaged, and not deleted:

- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`
- `sync.ffs_db`

No other generated or local artifact was found in the staged list. `docs/PROSOHM_GATE_2_7_STAGING_REPORT.md` is new and unstaged because it is this gate’s record, not part of the approved Group C list.

## 11. Sensitive-file assessment

The staged example environment file contains public release labels and example host names. It does not contain a secret. `VITE_INTERNAL_RELEASE` remains `false`.

`tests/test_phase4_lab_guard.py` uses the placeholder password `secret` inside monkeypatched URLs (`example.invalid` and `127.0.0.1`). Those strings are not live credentials. The test replaces `create_engine` before any connection.

No `.env` file, database file, backup, or production host was staged. `sync.ffs_db` was not opened and was not staged.

## 12. Dependencies verified

- `App.tsx` and `AnalyticsRoute.tsx` are both staged.
- `WorkforceHomeRedirect.tsx` is already in `2ec0c5d`, which is what `App.tsx` imports for `/workforce`.
- `ProjectWorkspaceViewSwitch.tsx` is staged because HEAD pages already import it.
- HR and sales headers used by the staged pages are already in `2ec0c5d`.
- `it_data_import_service.py` is staged with the regression tests. The asset and master services it calls are already in `2ec0c5d`.
- The lab helper those tests call is already in `2ec0c5d`.
- `CustomersPage.tsx` is the only approved path held. The other sales pages do not depend on it.

## 13. Validation performed

`PROTRACK_PHASE4` was not `migrate-lab` and was not changed. No Alembic command was run. No persistent database was opened by this gate.

Fresh pytest, in-memory SQLite via the existing test fixture, exit code 0:

`12 passed, 48 warnings in 16.83s`

Included:

- `tests/test_phase4_lab_guard.py` (all four tests)
- `tests/test_historical_timesheet_import.py::test_duplicate_week_skip`
- `tests/test_prosohm_quote_pdf_import.py::test_parse_prosohm_quote_golden_text`
- `tests/test_fixed_resource_overhead.py::test_team_salary_includes_non_primary_billable_when_no_primary_home`
- `tests/test_finance_wave1_closeout.py` receivables aging (both tests) and quote PDF confirm
- `tests/test_finance_quote_pdf_import.py::test_extract_quote_pdf_does_not_create_quote`
- `tests/test_connected_protrack_wave45.py::test_quote_extract_reports_ocr_unavailable_for_scanned_pdf`

These tests ran against the working tree, which still contains the unstaged deferred files. The tests above do not exercise Groups D, E, or F.

## 14. Validation not performed

- The IT asset spreadsheet import test was not re-run in this gate. Gate 2.3 recorded that pass before `2ec0c5d`. The call-site diff is staged, and that earlier run is not a fresh result on this index.
- PostgreSQL lab tests were not run. The skip conditions were reviewed in the diff only.
- The full pytest suite was not run.
- Frontend `tsc`, production build, ESLint, and Playwright were not run.
- No browser pass was made.

## 15. Remaining release blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 are unchanged. Gate 3 stays blocked. There is still no approved release hash, because nothing was committed. Groups D, E, and F remain deferred. `CustomersPage.tsx` still needs a split or a separate owner decision before it can be staged.

## 16. Proposed commit sequence

Do not create these commits until a later gate says so. Do not amend the existing 15 commits.

| Order | Title | Paths | Depends on | Risk |
|---|---|---|---|---|
| 1 | Require an explicit lab opt-in before Phase 4 database tests connect | The four Group A files | Helper already in `2ec0c5d` | Low. Bootstrap URL on loopback is still not name-restricted. |
| 2 | Finish the Gate 2.3 regression fixes and align the tests | The eight Group B files | Asset and master services already in `2ec0c5d` | IT import of a model without a make changes only the two import call sites. |
| 3 | Finish the analytics, HR, and sales navigation already started on HEAD | The twenty staged Group G files | Headers and permissions in `2ec0c5d`. `App.tsx` with `AnalyticsRoute.tsx`. | Customers page will not show the new sales header until the overlap is resolved. Playwright was not run. |
| 4 | Record the Gate 2.5 and 2.6 notes and the RC5 frontend example | The four Group C files | After the code commits that are accepted | Documentation describes scope that is staged but not yet committed. |

`CustomersPage.tsx` is not in commit 3. If the owner later accepts the account filter with Group E, that page should move with Group E, or the header-only edit should be split first.

## 17. Safety confirmation

- Branch and HEAD were rechecked before any `git add`.
- Only explicit paths were staged.
- Deferred Groups D, E, and F were not staged, except that the overlapping Customers page was also held.
- Excluded artifacts were not staged and were not deleted.
- No reset, clean, stash, discard, commit, push, merge, tag, or deploy.
- No production host, production database, or persistent migration.
- `PROTRACK_PHASE4` was not changed and the lab migration pathway was not used.
- Existing history was not rewritten.

Stop. The next step is a human review of `git diff --cached`, then a separate explicit commit authorization.
