# ProTrack Gate 2.6 — Approved scope verification

Date: 1 December 2026. This packet verifies the Gate 2.5 groups against the tree as it stands now. It does not stage files and it does not authorize a commit. Gate 3 stays blocked.

## 1. Executive summary

Gate 2.5’s inventory is no longer the live tree. While this gate was reading the worktree, HEAD moved from `c7aafad` to `2ec0c5dc66bad79db536bb5c8fca15d32c3d397d`. The new commit is “Refactor Navigation and Permissions for Analytics and HR Sections”, author Anurag Mohanan. This gate did not create it, did not amend it, and did not stage anything.

That commit mixes lab-migration guards, most of the Gate 2.2 and 2.3 application fixes, the release documents, and part of the usability navigation. It does not finish those groups. The IT import call site and the regression tests are still uncommitted, so the historical and IT fixes are not fully covered by the tests on HEAD. `App.tsx` still needs the untracked `AnalyticsRoute.tsx`.

Recommendations for what is still uncommitted:

| Group | Recommendation |
|---|---|
| A Lab migration, remainder | INCLUDE |
| B Regression fixes, remainder | INCLUDE |
| C Docs, remainder | INCLUDE after the code it describes |
| D Finance incomplete totals | REVIEW REQUIRED |
| E Inactive customers | REVIEW REQUIRED |
| F Delete 409 | REVIEW REQUIRED |
| G Usability, remainder | INCLUDE as one unit, to match the navigation commit already on HEAD |
| Exclusions | EXCLUDE |

No owner signature is recorded.

## 2. Gate 2.6 verdict

**PASS** for the verification packet.

PASS does not authorize `git add` or `git commit`.

## 3. Repository state

| Item | At the start of this gate | Now |
|---|---|---|
| Branch | `rca/shared-regression-recovery` | Same |
| HEAD | `c7aafad77d924d17b07ed03570ace05ca7f404cd` | `2ec0c5dc66bad79db536bb5c8fca15d32c3d397d` |
| Upstream | `origin/rca/shared-regression-recovery` | Same |
| Ahead / behind | 14 / 0 | 15 / 0 |
| Deletions | None | None |
| Renames | None | None |

`2ec0c5d` is 37 files, 2,927 insertions, 528 deletions. The 14 older commits were not rewritten.

## 4. Changes since Gate 2.5

Gate 2.5 reported 67 modified tracked paths and 18 untracked paths on `c7aafad`, with an empty index.

`2ec0c5d` then took 37 of those paths, including files Gate 2.5 had classified separately:

- Lab helper and three PostgreSQL skip tests, plus the allocation-race test.
- `settings.py`, quote invoice clearing, historical import defaults, `it_asset_service.py`, `it_master_data_service.py`.
- `deploy/README.md`, `.env.example`, `frontend/.env.example`.
- Gate 2 through 2.5 reports, the audit, the action plan, and the Stage 4–6 reports.
- Analytics hub, permissions, both sidebars’ shared pieces that were ready, HR and sales headers, workforce switch, page header.

Still modified or untracked after that commit: 46 tracked paths and 3 untracked paths. The four exclusion files are still dirty. Two documents edited only to record this gate (`PROTRACK_GATE_2_5_RELEASE_SCOPE_REVIEW.md` and `PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`) are dirty again because this gate added a pointer. They were part of `2ec0c5d` and now have that extra note.

## 5. Detailed group review

### Group A — Lab migration safety

**Recommendation: INCLUDE the remainder.** The committed helper is satisfactory. The tests that prove it are not all on HEAD yet.

`tests/pg_phase4_support.py` is in `2ec0c5d`. `lab_migration_opted_in()` is true only when `PROTRACK_PHASE4` is exactly `migrate-lab`. The value `1` does not connect. `ensure_phase4_database()` raises before `create_engine` when the flag is missing or different. `assert_lab_target()` refuses a host other than `127.0.0.1` or `localhost`, and refuses a database name outside the allowlist when the caller passes one. The app and migrator URLs are checked against `protrack_phase4` only. `DATABASE_URL` is not removed from the environment.

`tests/test_phase4_lab_guard.py` is still untracked. It patches `create_engine` to fail if called, and covers a missing flag, the value `1`, a remote host, and the database name `protrack`. Those four cases match the helper.

Still uncommitted, and required with that test file:

- `tests/test_pg_rls_coverage.py`
- `tests/test_pg_rls_runtime.py`
- `tests/test_sqlite_pg_loader.py`

Already in `2ec0c5d`: `tests/pg_phase4_support.py`, `tests/test_pg_phase4_workflow.py`, `tests/test_pg_rls_matrix.py`, `tests/test_pg_tenant_context.py`.

Loopholes, documented rather than treated as defects:

- Opt-in still migrates the local lab on purpose. That is the switch.
- `PROTRACK_BOOTSTRAP_URL` can retarget the bootstrap URL. The host must still be loopback. The bootstrap check does not restrict the database name to the allowlist; the app and migrator URLs do.
- The helper’s default URL contains a local lab password that was already in the repository. This report does not repeat it.
- Alembic was not run. The lab was not migrated in this gate.

Validation evidence is Gate 2.1, not a new run.

### Group B — Gate 2.2 and 2.3 regression fixes

**Recommendation: INCLUDE the remainder.** The application edits that are already committed are narrow. HEAD does not yet contain the tests, and it does not contain the IT import call that uses the new flag.

Already in `2ec0c5d`:

- `app/api/v1/settings.py` — public settings use the deployment tenant.
- `app/services/finance/quote_import_service.py` — clearing the invoiced flag deletes only lines whose note is exactly `Migrated from invoiced flag`, and only when there is no payment.
- `app/schemas/historical_timesheet_import.py` and `app/services/historical_timesheet_import_service.py` — `ignore_duplicate_check` defaults to false, so `duplicate_week_action=skip` runs.
- `app/services/it_asset_service.py` and `app/services/it_master_data_service.py` — `allow_model_without_make` exists. Interactive create still requires a make.
- `tests/test_shift_aware_allocation.py` — race threads copy context.

Still required, and not on HEAD:

- `app/services/it_data_import_service.py` — the only caller that passes `allow_model_without_make=True`. Without this file, import of `IT - 001` still raises “Make is required when specifying a model.” The committed flag is unused.
- `app/api/v1/system.py` — security policy returns `is_internal_release()` instead of a hardcoded true. Three lines.
- `tests/test_connected_protrack_wave45.py`
- `tests/test_finance_quote_pdf_import.py`
- `tests/test_finance_wave1_closeout.py`
- `tests/test_prosohm_quote_pdf_import.py`
- `tests/test_fixed_resource_overhead.py`
- `tests/test_historical_timesheet_import.py`

Assertions were not deleted. PDF tests still require quote number, tool number, customer match, and no `Quote` row after extract. The date test expects `2026-04-10` and also checks `13/04/2026`. Receivables tests still require amounts, days outstanding, and the aggregate buckets, and now require the due-date bucket names. The salary test still requires 60,000 salary and net below gross. The historical test still requires `rows_skipped == 1` and `rows_imported == 0`.

Evidence is Gate 2.2 (13 passed, 9 failed) and Gate 2.3 (the nine tests passed; historical and IT modules 16 passed). Those runs were on the dirty tree before `2ec0c5d`. They were not repeated on the new HEAD. HEAD without the remaining test files still contains the old failing assertions.

### Group C — Documentation and environment examples

**Recommendation: INCLUDE the small remainder after the code commits.** Most of this group is already in `2ec0c5d`.

Committed there: `.env.example`, `frontend/.env.example`, `deploy/README.md`, the audit, the action plan, and the Gate 2 through 2.5 reports. The examples use empty secret names and `CHANGE_ME` style placeholders. `deploy/README.md` now says PostgreSQL startup checks Alembic head `006_operational_evidence` and does not alter tables, and that seeds and sweeps still run. It does not claim a production deploy. SQLite versus PostgreSQL is stated as code behaviour. RR-02 is not described as closed.

Still dirty:

- `frontend/.env.production.example` — RC5 label only.
- `docs/PROTRACK_GATE_2_5_RELEASE_SCOPE_REVIEW.md` — one paragraph pointing at this gate.
- `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md` — Gate 2.6 status line.
- `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md` — this file.

No secret value was found in these diffs.

### Group D — Finance totals when no rate is locked

**Recommendation: REVIEW REQUIRED.** Do not treat `2ec0c5d` as approval of this group. None of these files are in that commit.

Previous behaviour on HEAD before these edits: `quote_ledger_inr` returned `outstanding_inr` and `awarded_inr` as `0.00` when conversion was excluded. Callers added those zeros into INR totals. The payload already had `conversion_excluded` and, on some routes, `excluded_unconverted_quotes`.

Current dirty behaviour:

- `fy_turnover_service.py` returns `None` for those INR amounts, sets `totals_status` to `incomplete`, and adds outstanding only when the value is not `None`.
- `dashboard_service.py` and `receivables_service.py` add `totals_status` and `incomplete_reason` (`missing_locked_conversion_rate`) beside the existing excluded count. They do not change the aging bucket rules.
- `management/business.py` drops excluded quotes from the cockpit sums and adds a sentence with the count.
- `FinanceFyTurnoverSection.tsx` shows “Incomplete · N quotes excluded, no locked rate”.
- `FinanceOverviewPanel.tsx` shows “Incomplete INR total · N quotes have no locked rate”.
- `FinanceQuotesPanel.tsx` is a small accompanying edit.

No dedicated test for `totals_status` was found in the dirty test set. Receivables UI was not found reading the new field; the overview and FY panels read the excluded count. Aggregation no longer treats a missing rate as a numeric zero in the FY and cockpit paths. A sum of converted quotes can still look complete if the reader ignores `totals_status`.

This is coherent with the currency commits already below `2ec0c5d`. It is a finance display change. RR-11 is unsigned. No live finance data was read. Logic was not changed in this gate.

### Group E — Inactive customers hidden by default

**Recommendation: REVIEW REQUIRED.**

`app/crud/customer.py` is still dirty. An empty filter now adds `Customer.is_active.is_(True)`. `is_active` in the query still filters to that boolean. `include_inactive=true` keeps both. Search, country, and the sales filters still apply after that.

`CustomersPage.tsx` already has `accountState` of `active` or `archived`, default `active`. It sends `is_active=false` only for archived. It does not send `include_inactive`. The new API default matches that screen. Quote and project pickers already drop inactive rows on the client (`is_active` / `is_active !== false`). Sales portfolio (`sales_allocation_service.py`, also still dirty) lists active customers only.

Inactive customers remain reachable with `is_active=false` or `include_inactive=true`. Existing quotes and projects are not rewritten. There is no new test for the default filter in the dirty tree. A client that listed every customer without a filter will stop seeing inactive rows.

### Group F — Foreign-key delete conflict

**Recommendation: REVIEW REQUIRED.** Keep it with the customer-delete checks. It is not customer-only.

`app/api/v1/router_factory.py` wraps `crud.delete` for every router built by that factory. On `IntegrityError` it rolls back and returns HTTP 409 with detail “This record is still referenced by other data and was not deleted. Archive it instead.” The delete is not committed. There is no cascade added in this diff. `ensure_can_delete` still runs first and can return its own validation error.

`master_data_delete_service.py` adds customer blockers for end-customer projects, child customers, sales profiles, contacts, activities, and notes. Those block before the database error when the delete entity is a customer.

`frontend/src/api/client.ts` was not changed. `getErrorMessage` uses the response `detail` when it can, and otherwise a generic 409 sentence. The new detail is a string, so callers that read `detail` show the archive sentence. Callers that ignore `detail` still show the generic sentence. No new frontend handler and no new test were added. A delete that is not referenced still returns 204.

### Group G — Partial usability navigation

**Recommendation: INCLUDE the remainder as one commit.** Do not split it. The owner’s `2ec0c5d` already changed the sidebar, the analytics hub, permissions, and the shared headers. The pages that use those headers are still dirty. Leaving them out keeps HEAD on the old page headers while the new header components sit unused. Taking the pages without `App.tsx` and `AnalyticsRoute.tsx` leaves the analytics route change half-applied in the worktree.

`AnalyticsRoute` allows the hub when the user has `MODULE_REPORTS_ANALYTICS` or `MODULE_REPORTS`, and otherwise sends them to `/dashboard`. The file comment says this matches the existing catalog and grants no new permission. `App.tsx` is the only importer. The route file is untracked. HEAD’s `App.tsx` does not import it, so HEAD builds. The dirty `App.tsx` does not build without the untracked file.

Headers committed in `2ec0c5d`: `HrWorkspaceHeader.tsx`, `SalesWorkspaceHeader.tsx`. Dirty pages that import them:

- `HrDashboardPage.tsx`, `OnboardingPage.tsx`, `TrainingPage.tsx`, `ExitProcessPage.tsx`, `PastEmployeesPage.tsx`, `HrProcessAuditPage.tsx`
- `CustomersPage.tsx`, `SalesContactsPage.tsx`, `SalesPortfolioPage.tsx`, `SalesWorkQueuePage.tsx`

Also in this remainder, and not separable if the planning-board card change ships with the same UI pass:

- `frontend/src/components/layout/AdminSidebar.tsx`
- `frontend/src/pages/EngineeringCalendarPage.tsx`
- `frontend/src/pages/ReportsPage.tsx`
- `frontend/src/components/projects/ProjectTable.tsx`
- `frontend/src/components/projects/command-center/ProjectBoardList.tsx`
- `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx` (untracked)
- `frontend/src/types/Ai.ts`
- `tests/test_planning_board.py`
- `frontend/e2e/resource-planning.spec.ts`

`permissions.ts` in `2ec0c5d` collapses reports to one Analytics label and HR to one entry with `activePaths`. Child routes are still listed. This gate did not find a removed route. Playwright was not run. Stage reports on HEAD mark the UI stages PARTIAL. ESLint was red at Gate 1 and was not re-run.

## 6. Exact file list per remaining group

### A remainder — INCLUDE

- `tests/test_pg_rls_coverage.py`
- `tests/test_pg_rls_runtime.py`
- `tests/test_sqlite_pg_loader.py`
- `tests/test_phase4_lab_guard.py`

### B remainder — INCLUDE

- `app/api/v1/system.py`
- `app/services/it_data_import_service.py`
- `tests/test_connected_protrack_wave45.py`
- `tests/test_finance_quote_pdf_import.py`
- `tests/test_finance_wave1_closeout.py`
- `tests/test_prosohm_quote_pdf_import.py`
- `tests/test_fixed_resource_overhead.py`
- `tests/test_historical_timesheet_import.py`

### C remainder — INCLUDE after code

- `frontend/.env.production.example`
- `docs/PROTRACK_GATE_2_5_RELEASE_SCOPE_REVIEW.md`
- `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`
- `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md`

### D — REVIEW REQUIRED

- `app/services/finance/dashboard_service.py`
- `app/services/finance/fy_turnover_service.py`
- `app/services/finance/receivables_service.py`
- `app/services/management/business.py`
- `frontend/src/components/finance/FinanceFyTurnoverSection.tsx`
- `frontend/src/components/finance/FinanceOverviewPanel.tsx`
- `frontend/src/components/finance/FinanceQuotesPanel.tsx`

### E — REVIEW REQUIRED

- `app/crud/customer.py`
- `app/services/sales_allocation_service.py`

### F — REVIEW REQUIRED

- `app/api/v1/router_factory.py`
- `app/services/master_data_delete_service.py`

### G remainder — INCLUDE together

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
- `frontend/src/pages/admin/CustomersPage.tsx`
- `frontend/src/pages/admin/SalesContactsPage.tsx`
- `frontend/src/pages/admin/SalesPortfolioPage.tsx`
- `frontend/src/pages/admin/SalesWorkQueuePage.tsx`
- `frontend/src/components/projects/ProjectTable.tsx`
- `frontend/src/components/projects/command-center/ProjectBoardList.tsx`
- `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx`
- `frontend/src/types/Ai.ts`
- `tests/test_planning_board.py`
- `frontend/e2e/resource-planning.spec.ts`

### Exclude

- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`
- `sync.ffs_db`

## 7. Test evidence

| Evidence | When | Applies to |
|---|---|---|
| Gate 2.1 lab guard | Before `2ec0c5d` | Group A. Not re-run here. |
| Gate 2.2, 13 passed / 9 failed | Before `2ec0c5d` | Group B application fixes that are now committed, plus tests that are not. |
| Gate 2.3, nine tests passed; 16 historical/IT tests passed | Before `2ec0c5d` | Group B. HEAD alone does not contain those test edits. |
| Gate 1 `tsc` and `npm run build` | Earlier dirty tree | Not repeated. |
| Playwright | Not run | Group G expectation change is unverified. |
| Groups D, E, F | No test run found for these dirty lines | Review only. |

This gate ran no pytest, no build, and no Alembic.

## 8. Risks

- `2ec0c5d` is one commit with a navigation message and regression files inside it. History was not split. Do not amend it.
- HEAD’s IT import still rejects a model without a make until `it_data_import_service.py` is committed.
- HEAD’s quote, date, aging, salary, and historical tests are still the old assertions. A fresh suite on HEAD should fail those until group B’s tests land.
- Dirty `App.tsx` does not build without untracked `AnalyticsRoute.tsx`. HEAD does build.
- Group D can show a partial INR total unless the reader honours `totals_status`.
- Group E changes every default customer query, not only the sales screen.
- Group F changes every factory delete, not only customers. The UI message depends on `detail` being read.
- RR-02, RR-04, RR-05, RR-06, and RR-11 are unchanged.

## 9. Exclusions

Confirmed out of every proposed commit:

| Path | Reason |
|---|---|
| `app/api/v1/__pycache__/router_factory.cpython-313.pyc` | Bytecode for the uncommitted router edit. |
| `data/health_history.json` | Local health samples. |
| `docs/IT_IMPORT_RESULT.md` | Generated import log. No secret value. Names `accounts.xlsx`. |
| `sync.ffs_db` | Local sync database. Not opened. |

Also keep out, as in Gate 2.5: `frontend/dist/`, `*.db`, `Backups/`, `uploads/`, `.env`, and `docs/migration-sources/*.xlsx`. None of those are in the current status list. `.gitignore` was not changed.

## 10. Proposed commit sequence

Do not run these. `2ec0c5d` stays as it is.

| Order | Title | Files | Depends on | Evidence | Risk | Status |
|---|---|---|---|---|---|---|
| 1 | Finish the lab-migration guard tests | Group A remainder | Helper already in `2ec0c5d` | Gate 2.1 | Low | INCLUDE |
| 2 | Finish the Gate 2.2 and 2.3 regression fixes | Group B remainder | Asset and master services already in `2ec0c5d` | Gate 2.3, not re-run on this HEAD | IT import stays broken on HEAD until this lands | INCLUDE |
| 3 | Complete the usability navigation already started | Group G remainder | Headers and permissions already in `2ec0c5d`. `App.tsx` and `AnalyticsRoute.tsx` together. | Stage reports PARTIAL. Build not repeated. | Playwright unrun | INCLUDE as one commit |
| 4 | Show incomplete finance totals when a rate is missing | Group D | Currency behaviour already below HEAD | Inspection only | Unsigned finance change | REVIEW REQUIRED |
| 5 | Hide inactive customers and refuse referenced deletes | Groups E and F together | Sales module already on the branch | Inspection only | Default lists and every factory delete | REVIEW REQUIRED |
| 6 | Record Gate 2.6 | Group C remainder | After the code commits that are accepted | This report | Doc drift if committed first | INCLUDE last |

## 11. Owner approval matrix

The commit `2ec0c5d` is not an approval of groups D, E, or F. It is not amended here. Blank decision cells are still open.

| Group | Recommendation | Reason | Risk | Dependencies | Evidence | Owner decision |
|---|---|---|---|---|---|---|
| A remainder | INCLUDE | Opt-in is exact. Remaining tests close the gap the commit left. | A mis-set bootstrap URL on loopback can still target another local database name for the bootstrap connection only. | `2ec0c5d` helper | Gate 2.1 | |
| B remainder | INCLUDE | Without `it_data_import_service.py` and the tests, HEAD does not match the Gate 2.3 result. | Duplicate-week default is already committed. | Asset and master services in `2ec0c5d` | Gate 2.3, historical | |
| C remainder | INCLUDE after code | Examples and the new note. No secrets. | None if it follows the code. | Accepted code commits | Doc review | |
| D | REVIEW REQUIRED | Missing rate is no longer summed as zero. No new test. | A total can still be misread if `totals_status` is ignored. | Currency commits | Inspection | |
| E | REVIEW REQUIRED | API default now matches the customer screen. Other clients change. | Archived customers disappear from unfiltered lists. | Sales module | Inspection | |
| F | REVIEW REQUIRED | 409 and rollback instead of an integrity error. Broader than customers. | Generic UI text if `detail` is dropped. | Group E if both ship | Inspection | |
| G remainder | INCLUDE | Completes the navigation commit. Must stay one commit. | Partial UI, Playwright not run. | Headers in `2ec0c5d` | Stage reports | |
| Exclusions | EXCLUDE | Generated or local. | None. | None | File type | |

## 12. Remaining release blockers

| ID | Status |
|---|---|
| RR-01 | Open. `2ec0c5d` is not a reviewed release hash. The tree is still dirty. |
| RR-02 | Open. Startup design unchanged. |
| RR-04 | Partial. No new restore. |
| RR-05 | Partial. Host not opened. |
| RR-06 | Partial. No suite on `2ec0c5d`. |
| RR-11 | Open. Group D is unsigned. |

## 13. Safety confirmation

- No `git add`, `git commit`, `git push`, merge, tag, or deploy was run by this gate.
- `2ec0c5d` was observed after the first status read. It was not created or amended here.
- No reset, clean, stash, or discard.
- No production access and no migration.
- `PROTRACK_PHASE4` was not changed.
- `sync.ffs_db` was not opened.
- No secret value is written in this report.

Stop and wait for an explicit instruction before staging or committing.
