# ProTrack Gate 2.8 — Independent staged diff review

Date: 1 December 2026. Read-only. This gate does not stage, unstage, commit, amend, or authorize a commit.

## 1. Executive summary

The review baseline has changed. There is no staged release candidate to review.

HEAD is `dd70117aaf769fb0b475689987178ad8656a764f`, not `2ec0c5d`. The branch is 16 commits ahead and 0 behind. The index is empty. `git diff --cached` has no files.

The new commit, “Update release documentation and introduce Gate 2.6 verification” by Anurag Mohanan at 17:27:09 +0530, sits on top of `2ec0c5d`. Its parent is the Gate 2.7 baseline. The patch contains the 36 paths that were staged at the end of Gate 2.7, plus `docs/PROSOHM_GATE_2_7_STAGING_REPORT.md`, which was untracked and not part of that staged set. Deferred Groups D, E, and F, `CustomersPage.tsx`, and the four excluded artifacts are still unstaged.

This gate did not create or amend that commit. Because the index is empty, this review does not certify the code inside `dd70117`.

## 2. Verdict

**BLOCKED.**

The Gate 2.8 target was the staged index. That index no longer holds the 36 paths. Recommending a commit from this gate would describe a candidate that is not staged. The repository state has to be reconciled before any further commit authorization.

This is a baseline block. It is not a newly confirmed security or data-integrity defect in application code. No line-level defect was opened against the empty index.

## 3. Verified baseline

| Item | Expected from Gate 2.7 | Verified now |
|---|---|---|
| Branch | `rca/shared-regression-recovery` | `rca/shared-regression-recovery` |
| HEAD | `2ec0c5dc66bad79db536bb5c8fca15d32c3d397d` | `dd70117aaf769fb0b475689987178ad8656a764f` |
| HEAD subject | Refactor Navigation and Permissions for Analytics and HR Sections | Update release documentation and introduce Gate 2.6 verification |
| Upstream | `origin/rca/shared-regression-recovery` | same |
| Ahead / behind | 15 / 0 | 16 / 0 |
| Staged paths | 36 | 0 |
| Index | The approved separable scope | Empty. `git diff --cached --stat` printed nothing |

Parent of HEAD is `2ec0c5d`. History before that parent was not rewritten by this gate. This gate did not run `git log` rewrite operations, reset, or commit.

## 4. Staged file count

**0.**

`git diff --cached --name-status` is empty. There is no staged addition, modification, deletion, or rename.

## 5. Group-by-group review

There is no staged diff for Groups A, B, C, or G. The files that were in those groups at the end of Gate 2.7 are now inside `dd70117`, together with the Gate 2.7 report. This gate did not re-read that commit as a substitute staged review.

Unstaged, and not in `dd70117`:

- Group D: `dashboard_service.py`, `fy_turnover_service.py`, `receivables_service.py`, `management/business.py`, `FinanceFyTurnoverSection.tsx`, `FinanceOverviewPanel.tsx`, `FinanceQuotesPanel.tsx`
- Group E: `customer.py`, `sales_allocation_service.py`, and `CustomersPage.tsx`
- Group F: `router_factory.py`, `master_data_delete_service.py`
- Exclusions: `router_factory.cpython-313.pyc`, `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`, `sync.ffs_db`

## 6. Lab migration safety review

No lab-migration change is staged. `tests/test_phase4_lab_guard.py`, `tests/test_pg_rls_coverage.py`, `tests/test_pg_rls_runtime.py`, and `tests/test_sqlite_pg_loader.py` are in `dd70117`, not in the index.

`PROTRACK_PHASE4` was not read for modification and was not changed. No migration was run. No production database was opened. This gate does not claim the committed guard tests are newly re-verified.

## 7. Regression fix review

No regression fix is staged. The Gate 2.7 staged modules now appear only in `dd70117`:

- `app/api/v1/system.py`
- `tests/test_connected_protrack_wave45.py`
- `tests/test_finance_quote_pdf_import.py`
- `tests/test_finance_wave1_closeout.py`
- `tests/test_prosohm_quote_pdf_import.py`
- `tests/test_fixed_resource_overhead.py`
- `tests/test_historical_timesheet_import.py`

No new test run was performed. The Gate 2.7 result of 12 passed remains a prior result. It is not fresh evidence on this HEAD.

## 8. IT import review

`app/services/it_data_import_service.py` is not staged. It is one of the files in `dd70117`. The IT spreadsheet import test was not run in Gate 2.7 and was not run here. This gate does not claim that `IT - 001` passes on HEAD.

## 9. Navigation and permission review

No navigation file is staged. `App.tsx`, `AnalyticsRoute.tsx`, the HR and sales pages that were staged, `AdminSidebar.tsx`, the project board files, `Ai.ts`, `test_planning_board.py`, and `resource-planning.spec.ts` are in `dd70117`.

`CustomersPage.tsx` is still modified and unstaged. It was not part of `dd70117`. The overlap with the inactive-customer control is unchanged in the working tree.

Playwright and the frontend build were not run.

## 10. Documentation and environment review

No documentation file is staged. `dd70117` adds:

- `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md`
- `docs/PROSOHM_GATE_2_7_STAGING_REPORT.md`
- the Gate 2.5 banner and the action-plan note
- `frontend/.env.production.example` (`RC4` to `RC5` in the earlier staged diff)

The Gate 2.7 report was untracked at the end of that gate and was not in the 36 staged paths. It is in this commit. That is a scope difference between the reviewed index and the commit that replaced it. The commit message names documentation and Gate 2.6. The patch also contains the lab tests, regression fixes, IT import call sites, and navigation files.

## 11. Cross-module impact

Nothing staged can affect authentication, permissions, tenant isolation, finance, HR, sales, IT, projects, timesheets, analytics, the database, or an API contract.

The unstaged finance, customer, and delete-conflict edits are still in the working tree. They do not interact with an empty index. They would interact with a future commit of those files. They were not part of `dd70117`.

## 12. Staged versus unstaged dependency review

No staged path has a mixed staged/unstaged diff, because nothing is staged.

`git status --porcelain` shows 15 unstaged modifications and no untracked files other than this report once it is written. Every unstaged path is in Group D, Group E, Group F, or the exclusion list. `CustomersPage.tsx` remains the overlap that Gate 2.7 refused to stage.

`dd70117` compared with `2ec0c5d` is 37 files, 853 insertions, 50 deletions. The 36 Gate 2.7 paths are all in that list. The one extra path is `docs/PROSOHM_GATE_2_7_STAGING_REPORT.md`. There is no deletion or rename in that commit. `CustomersPage.tsx` and the deferred and excluded paths are absent from it.

## 13. Findings table

| ID | Severity | Location | Description | Evidence | Impact | Corrective action |
|---|---|---|---|---|---|---|
| G28-01 | HIGH | Index and HEAD | The staged candidate is gone. HEAD moved from `2ec0c5d` to `dd70117` and the index is empty. | `git rev-parse HEAD`, `git diff --cached --name-status` empty, ahead/behind 0/16. Parent of HEAD is `2ec0c5d`. | This gate cannot recommend commit authorization for a 36-path index that no longer exists. | Do not authorize another commit of this scope. Do not amend `dd70117`. Decide whether that commit is accepted as history. |
| G28-02 | MEDIUM | `dd70117` file list | The commit is one patch, not the four separate groups proposed in Gate 2.7, and it includes the Gate 2.7 report that was outside the 36 staged paths. | `git diff --name-status 2ec0c5d..HEAD` lists 37 paths. The extra path is `docs/PROSOHM_GATE_2_7_STAGING_REPORT.md`. Subject line covers documentation only. | History does not match the proposed sequence. The message under-describes the code in the patch. | Leave the commit in place unless the owner explicitly asks for a rewrite. A rewrite is not requested and was not done. |
| G28-03 | INFORMATIONAL | Working tree | Deferred and excluded files are still unstaged, including `CustomersPage.tsx`. | `git status --porcelain` lists those 15 paths and no others before this report. | Groups D, E, and F are still not in HEAD. The Customers page still mixes the sales header with the inactive-account control. | Keep them unstaged until a later, explicit decision. |

No CRITICAL finding was confirmed. No application defect was opened, because there is no staged code to inspect.

## 14. Tests and validation evidence

Gate 2.7 reported 12 passed on an in-memory SQLite run of the lab-guard file and selected Gate 2.3 tests. That run was before `dd70117`, against a dirty tree that still contained the unstaged deferred files. This gate did not repeat it.

Not treated as verified:

- IT spreadsheet import test
- Full pytest suite
- Frontend build
- Playwright
- Any test executed on `dd70117`

No test, build, or migration was run in this gate.

## 15. Validation gaps

- The current HEAD has no fresh test run recorded by this gate.
- The IT import test remains unrun.
- Navigation and permissions in `dd70117` have no Playwright or build result from this gate.
- The empty index needs no functional test. The gap is that the committed patch was not independently re-reviewed line by line after it left the index.

## 16. Remaining release blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 are unchanged. Gate 3 stays blocked.

`dd70117` is an additional unpushed commit. It is not an approved release hash from this review. Groups D, E, and F are still uncommitted. `CustomersPage.tsx` is still unstaged.

## 17. Recommended corrective actions

1. Treat `dd70117` as owner-created history. Do not amend it in a follow-up gate unless the owner explicitly asks.
2. Do not stage the remaining working-tree files as part of closing this review.
3. If the owner wants a code verdict on `dd70117`, that is a separate read-only review of the commit, not a review of the index.
4. Keep Groups D, E, and F, `CustomersPage.tsx`, and the four artifacts out of the index until a later instruction names them.
5. A later validation gate, if authorized, can run the IT import test and a frontend build against this HEAD without migrating a database.

## 18. Commit readiness recommendation

**Not ready for a new commit authorization.**

There is nothing staged. The scope Gate 2.7 had staged is already in `dd70117`, with the Gate 2.7 report added. This review does not approve that commit, and it does not ask for another one.

## Safety confirmation

- No file other than this report was written.
- This report is unstaged.
- Nothing was staged or unstaged.
- No commit, amend, push, merge, tag, deploy, reset, clean, stash, or discard.
- No migration, production access, or change to `PROTRACK_PHASE4`.

Stop. Wait for an explicit next instruction.
