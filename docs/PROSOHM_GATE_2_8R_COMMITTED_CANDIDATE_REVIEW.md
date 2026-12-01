# ProTrack Gate 2.8R — Committed candidate review

Date: 1 December 2026. Read-only review of `dd70117`. This gate does not stage, commit, amend, push, or authorize a release.

## 1. Executive summary

`dd70117` is a single commit on `rca/shared-regression-recovery`. Its parent is `2ec0c5d`. The index is empty. The branch is 16 commits ahead and 0 behind.

The commit contains 37 paths: the 36 paths that were staged at the end of Gate 2.7, plus `docs/PROSOHM_GATE_2_7_STAGING_REPORT.md`. It does not contain Groups D, E, or F, `CustomersPage.tsx`, or the four excluded artifacts.

The application edits in the commit are narrow. The security-policy response now uses `is_internal_release()` instead of a hardcoded `True`. Both IT import `create_asset` calls pass `allow_model_without_make=True`, which is the flag that lets a source asset number be stored when the row has a model and no make. Interactive create still defaults that flag to false. The lab tests refuse a connection unless `PROTRACK_PHASE4` is exactly `migrate-lab` and the target is a loopback allowlisted database, except the SQLite-to-PostgreSQL loader test, which only checks that the bootstrap host is loopback.

No critical defect was confirmed in the commit diff. The IT spreadsheet test, the full suite, the frontend build, and Playwright were not run against this commit. The action-plan acceptance section still names an older HEAD. The commit message describes documentation only.

Verdict: **PARTIAL**. The candidate can go to a separate validation gate. This review does not authorize a push, a merge, or production use.

## 2. Gate verdict

**PARTIAL.**

There is no confirmed safety or data-integrity defect that blocks reading the commit. Material validation of the IT import change and of the frontend build is still absent, and the committed action plan contradicts itself about which revision is current.

## 3. Commit baseline

| Item | Verified value |
|---|---|
| Branch | `rca/shared-regression-recovery` |
| HEAD | `dd70117aaf769fb0b475689987178ad8656a764f` |
| Upstream | `origin/rca/shared-regression-recovery` |
| Ahead / behind | 16 / 0 |
| Index | Empty. `git diff --cached` lists no paths |
| Working tree | 15 modified unstaged paths, plus untracked Gate 2.8 and this report |

The expected baseline matches. Nothing in this gate changed HEAD, the index, or those working-tree files.

## 4. Commit identity and parent

| Item | Value |
|---|---|
| Hash | `dd70117aaf769fb0b475689987178ad8656a764f` |
| Subject | Update release documentation and introduce Gate 2.6 verification |
| Author | Anurag Mohanan |
| Committer | Anurag Mohanan |
| Date | 2026-12-01 17:27:09 +0530 |
| Parent | `2ec0c5dc66bad79db536bb5c8fca15d32c3d397d` |

The parent subject is “Refactor Navigation and Permissions for Analytics and HR Sections”. This gate did not create or amend either commit.

The message body mentions only the Gate 2.5 banner, the action plan, and the Gate 2.6 document. The patch also contains application code, tests, and navigation.

## 5. Actual commit scope

Review range: `2ec0c5d` → `dd70117`.

37 files changed, 853 insertions, 50 deletions. No deletions. No renames. Five additions and 32 modifications:

- `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md`
- `docs/PROSOHM_GATE_2_7_STAGING_REPORT.md`
- `frontend/src/routes/AnalyticsRoute.tsx`
- `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx`
- `tests/test_phase4_lab_guard.py`

Groups, from the commit diff itself:

- A: `tests/test_pg_rls_coverage.py`, `tests/test_pg_rls_runtime.py`, `tests/test_sqlite_pg_loader.py`, `tests/test_phase4_lab_guard.py`
- B: `app/api/v1/system.py`, `app/services/it_data_import_service.py`, and the six regression test modules
- G: `App.tsx`, `AnalyticsRoute.tsx`, `AdminSidebar.tsx`, the HR pages, three sales pages, calendar, reports, project board files, `Ai.ts`, `test_planning_board.py`, `resource-planning.spec.ts`
- C: `frontend/.env.production.example`, the Gate 2.5 and action-plan edits, the Gate 2.6 document, and the Gate 2.7 report

`CustomersPage.tsx` is not in the name-status list.

## 6. Group A review

`tests/pg_phase4_support.py` is not modified by this commit. It already refuses `ensure_phase4_database()` unless `PROTRACK_PHASE4` is exactly `migrate-lab`, then refuses a non-loopback host before `create_engine`. The app and migrator URLs must use the database name `protrack_phase4`. The bootstrap URL is checked for loopback only.

The new `tests/test_phase4_lab_guard.py` replaces `create_engine` with a function that raises. It expects a refusal when the flag is missing, when the flag is `1`, when the bootstrap host is `example.invalid`, and when the app URL database is `protrack`. Those tests do not open a database.

`tests/test_pg_rls_coverage.py` and `tests/test_pg_rls_runtime.py` no longer run merely because `PROTRACK_APP_DATABASE_URL` is set. They skip unless the same opt-in is set and `assert_lab_target` accepts a loopback database named `protrack_phase4` or `protrack_test`.

`tests/test_sqlite_pg_loader.py` adds `assert_lab_target(BOOTSTRAP)` before `create_engine`. It does not pass an allowlist, and its skip condition is still `PROTRACK_RUN_PG_LOADER`, not `migrate-lab`. A loopback bootstrap URL can still be used to create a database when that separate flag is set. The new line does refuse a non-loopback host. That is tighter than the parent, and it is not the same guard as the RLS tests.

This commit does not add a production migration path. It does not change Alembic, `DATABASE_URL` handling, or `PROTRACK_PHASE4`.

## 7. Group B review

This commit does not change tenant context, the synthetic invoice ledger, or the allocation race. Those edits are already in the parent and are not reopened here. The historical import service is also unchanged in this commit: `ignore_duplicate_check` already defaults to false, and duplicate detection still runs when that flag is false. The test change is only the failure message on `rows_skipped == 1`. The expected count is still 1.

Quote PDF tests now patch `document_intelligence_service.extract_raw_document_text` and return a `RawExtraction`, which is the function the current extract path calls. The scanned-PDF test no longer patches the removed `extract_prosohm_quote_text`. It still requires `text_extractable` false, `ocr_used` false, and the OCR-unavailable warning for the payload `%PDF-scan`.

The golden date assertion is now `2026-04-10`, with direct checks that `parse_prosohm_date("10/04/2026")` and `parse_prosohm_date("13/04/2026")` return those ISO dates. The day-first contract is still asserted.

Receivables tests send `due_date` and `invoice_number`. They require `31_60_overdue` and `90_plus_overdue` on the row, and they still require the legacy aggregate keys `31_60` and `90_plus`, the outstanding amount, and the absence of the settled quote.

The salary test no longer expects gross profit of 90000 from the pipeline amount passed into the rollup. The committed rollup comment states that period revenue is awards in the window plus retainer, not the open pipeline. The test still requires salary 60000, pipeline `quote_revenue_inr` 100000, month signal 0, gross 0, operating cost at least 60000, and net profit below gross. That matches `gross_profit = revenue - period_estimated` in the committed dashboard service.

`read_security_policy` is still admin-only. `internal_release_mode` now follows `INTERNAL_RELEASE` (default true when the variable is unset). Production security already refuses `INTERNAL_RELEASE=true`. The old hardcoded `True` could disagree with that flag. Session timeout in this response is still the literal 480. This commit does not change that number.

## 8. IT import review

`app/services/it_data_import_service.py` is in the commit. The only hunks are `allow_model_without_make=True` on the hardware-workbook `create_asset` call and on the assets-sheet `create_asset` call. Those are the only two `create_asset` calls in the file.

Both calls still pass `asset_number` from the source row unless the row is marked as a generated number. The assets path also still passes `legacy_asset_number` from the row or from that same number.

`create_asset` defaults `allow_model_without_make` to false. `resolve_masters_for_asset` raises “Make is required when specifying a model.” unless the flag is true. When the flag is true and there is no make, it leaves `resolved_model_id` unset and keeps the model text. Other validations in that function, including inactive type, unknown make id, and model/make mismatch, are unchanged.

`tests/test_it_data_import.py` is not part of this commit. At HEAD it still asserts `asset_number == "IT - 001"` in the preview and `any(a.asset_number == "IT - 001")` after commit. That is the contract this flag is there to satisfy. This gate did not run that test. Gate 2.7 did not run it either. No pass is claimed.

## 9. Group G navigation and permissions review

`/analytics` remains inside `ProtectedRoute` and `RequirePasswordChangedRoute`. The commit removes the `ModuleRoute` that required only `MODULE_REPORTS_ANALYTICS` and wraps the hub in `AnalyticsRoute`. That component redirects to `/dashboard` unless the user has `MODULE_REPORTS_ANALYTICS` or `MODULE_REPORTS`. It does not grant a new module.

The nav configuration already in the parent lists an Analytics item for each of those modules, both with path `/analytics`. The route change matches that nav. `accessControl.ts`, which this commit does not modify, still maps the path `/analytics` to `MODULE_REPORTS_ANALYTICS` only. The route guard and that path map are not the same rule. A user who has only `reports` can open the hub. That user already had a nav entry to `/analytics` before this commit. Authentication is still required.

`/workforce` renders `WorkforceHomeRedirect`, which was already in the parent. It navigates to `workforceDefaultPath`, or to `/dashboard` when that list is empty. The new route does not render an HR page by itself.

HR pages in this commit add `HrWorkspaceHeader`. Sales contacts, portfolio, and work queue add `SalesWorkspaceHeader`. Those components are in the parent. Calendar replaces its page header with `WorkforceWorkspaceHeader`. Reports adds an Analytics link under the same two-module check as `AnalyticsRoute`. None of these hunks remove a route.

`AdminSidebar` highlights an item when `activePaths` contains the current pathname. It does not change which items are visible.

`ProjectWorkspaceViewSwitch` is new and is already imported by `PlanningBoardPage.tsx` and `ProjectsPage.tsx` in the parent, so the commit supplies the missing module. The board and table hunks change labels to milestone wording and quoted/actual hours. `Ai.ts` and `test_planning_board.py` add `part_description`, `completed_milestones`, and `total_milestones` to the card contract. The Playwright spec expects the Workforce heading. Playwright was not run.

The committed navigation group does not import `CustomersPage.tsx` and does not need the unstaged customer filter.

## 10. Group C documentation review

`frontend/.env.production.example` changes `VITE_RELEASE_CANDIDATE` from `RC4` to `RC5`. `VITE_INTERNAL_RELEASE` stays `false`. The file has example host names and no secret.

The Gate 2.5 document gains one banner: its inventory describes `c7aafad`, and HEAD later moved to `2ec0c5d`. That banner is accurate for the parent of this commit. It does not describe `dd70117`.

The action-plan header says Gates 2.3 through 2.6 are review-only and do not authorize Gate 3 or a deployment. That is consistent with the code. The Gate 2.6 section says nothing was staged or committed by that gate and names HEAD `2ec0c5d`. That was true of Gate 2.6. The acceptance block earlier in the same file still says HEAD remains `c7aafad` and that the release changes are uncommitted. That sentence is stale inside this commit.

The Gate 2.6 document is a review packet. It recommends groups and leaves owner decisions blank. It does not say the product is released.

## 11. Gate 2.7 report inclusion assessment

`docs/PROSOHM_GATE_2_7_STAGING_REPORT.md` was not one of the 36 staged paths. It is in this commit. Including it is a scope addition, not by itself a defect.

The report’s own verdict is PARTIAL. It says it does not authorize a commit. It records 12 passed tests, names the IT import test and the frontend build as not run, and says `CustomersPage.tsx` was left unstaged. Those statements match what Gate 2.7 did. It describes a staged index. That description is historical. The live index is now empty and those files are in this commit. The report does not say the candidate is production-ready, and it does not claim the IT spreadsheet test passed.

It belongs with the other gate records. It does not expand runtime behavior.

## 12. Deferred scope verification

`git diff --name-status 2ec0c5d..dd70117` does not contain:

- Group D: `dashboard_service.py`, `fy_turnover_service.py`, `receivables_service.py`, `management/business.py`, or the three finance panels
- Group E: `customer.py`, `sales_allocation_service.py`, `CustomersPage.tsx`
- Group F: `router_factory.py`, `master_data_delete_service.py`

`CustomersPage.tsx` is absent from the commit. Its Active/Archived control is not part of the candidate.

## 13. Excluded artifacts verification

None of these paths are in the commit diff:

- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`
- `sync.ffs_db`

They remain modified in the working tree. They were not removed.

## 14. Working-tree separation

The 15 unstaged modifications are exactly Groups D, E, and F, `CustomersPage.tsx`, and the four excluded artifacts. The committed files have no unstaged remainder.

Unstaged finance edits add `totals_status` fields. They do not rewrite the committed aging buckets or the committed gross-profit formula. Unstaged customer filtering is not imported by the committed pages. A dirty worktree would show those extra finance fields and the customer-page control at runtime. The commit object does not. The candidate can be read without those files.

## 15. Findings

| ID | Severity | Location | Evidence | Impact | Action |
|---|---|---|---|---|---|
| G28R-01 | LOW | Commit message | Subject and body name only the Gate 2.5, 2.6, and action-plan docs. `git diff --name-status` includes `system.py`, `it_data_import_service.py`, tests, and navigation. | A reader of the message alone will miss the code change. | Leave the commit. Do not amend unless the owner explicitly asks. |
| G28R-02 | LOW | `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md` acceptance block | Header and Gate 2.6 section describe later HEADs. The acceptance block still says HEAD remains `c7aafad` and the release changes are uncommitted. | The same document gives two current revisions. | Correct that paragraph in a later documentation edit. Do not treat it as the live baseline. |
| G28R-03 | LOW | `tests/test_sqlite_pg_loader.py` `_admin` | Skip is `PROTRACK_RUN_PG_LOADER`. `assert_lab_target(BOOTSTRAP)` checks loopback and is called without `allowed_databases`. | A loopback bootstrap URL can still create a database when that flag is set. A non-loopback host is refused. | Keep the loader flag off. A later test change can require `migrate-lab` and an allowlist if the owner wants the same rule as the RLS tests. |
| G28R-04 | INFORMATIONAL | `AnalyticsRoute.tsx` and `accessControl.ts` | The route allows `reports` or `reports_analytics`. The path map still binds `/analytics` to `reports_analytics` only. The parent nav already points both modules at `/analytics`. | Reports-only users can open the hub. They already had that nav link. Login is still required. | No change required for this candidate. Align the path map later if one module should own the path. |
| G28R-05 | INFORMATIONAL | Gate 2.7 report inside `dd70117` | The report says the scope is staged and the verdict is PARTIAL. The index is now empty. | The report is a record of the staging gate, not the live index. | Read it as history. |
| G28R-06 | INFORMATIONAL | `tests/test_it_data_import.py` | The file is not in the commit and still expects `IT - 001`. The service flag that supports that expectation is in the commit. The test was not run on this commit. | The implementation matches the test contract in code. Execution is unproven on this HEAD. | Run that test in a later validation gate. |

No CRITICAL or HIGH defect was confirmed. No tenant-isolation bypass, permission grant of a new module, or production migration path was found in the diff.

## 16. Validation evidence

This gate ran no tests and no build.

Gate 2.7 recorded `12 passed` on in-memory SQLite for the lab-guard module and selected quote, receivables, gross-profit, and duplicate-week tests. That run happened before this commit object existed. The bytes of those test files and of `it_data_import_service.py` match what was staged and then committed. The run is prior evidence for those cases. It is not a fresh run of `dd70117`, and it did not include the IT spreadsheet test.

## 17. Validation gaps

Not run on this commit, and not claimed as passed:

- `tests/test_it_data_import.py`
- Full pytest
- Frontend `tsc` and production build
- Playwright, including `resource-planning.spec.ts`
- PostgreSQL lab tests

## 18. Remaining release blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 remain open. Gate 3 stays blocked. This commit is not an approved release hash and has not been pushed.

Groups D, E, and F and `CustomersPage.tsx` are still uncommitted. The four excluded artifacts are still dirty.

## 19. Recommended corrective actions

1. Do not amend `dd70117`.
2. Do not stage the remaining working-tree files as a follow-up to this review.
3. Authorize a separate validation gate if you want the IT import test and a frontend build on this HEAD, without `PROTRACK_PHASE4=migrate-lab` and without a persistent database.
4. Correct the action-plan acceptance paragraph when documentation is next edited, so it no longer says the current HEAD is `c7aafad`.

## 20. Commit candidate readiness assessment

`dd70117` is a coherent candidate for a **validation** gate. It is not ready to push, merge, tag, or deploy. The code review found no material functional defect. The IT import behavior is implemented as intended and is not execution-proven on this commit. Frontend navigation is internally consistent with the parent headers and nav, and it has no build or browser evidence from this gate.

## Safety confirmation

- Only this report was written.
- This report is unstaged.
- No source file, existing document, index entry, or commit was changed.
- No migration, production access, or change to `PROTRACK_PHASE4`.

Stop. Wait for an explicit next instruction.
