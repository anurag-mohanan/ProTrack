# ProTrack Gate 2.9R — Candidate validation

Date: 2 December 2026. Validation of the authorized HEAD. This report does not stage, commit, or authorize a push, merge, or deployment.

## 1. Executive summary

HEAD matches `53bfc42598d9a72c812c661d0b404ff41ac029c0`. The branch is `rca/shared-regression-recovery`, 17 commits ahead and 0 behind. The index is empty. The only difference from parent `dd70117` is the two Gate 2.8 review documents.

The shell `DATABASE_URL` points at the development `protrack.db`. Pytest was run with a process-local temporary SQLite file and `PROTRACK_FX_LIVE=0`. `PROTRACK_PHASE4` was not changed and was not `migrate-lab`. The development database was not the pytest target.

The targeted backend modules passed (99). The full backend suite passed (1550 passed, 17 skipped, 0 failed). The frontend production build succeeded. Playwright was not run, because its setup rewrites the admin user in whatever database the API process uses, and that database is `protrack.db`.

The working tree still contains the unstaged Group D, E, and F edits, `CustomersPage.tsx`, and the four excluded artifacts. Pytest imports the working tree, so those results include that unstaged code. They are not a clean checkout of `53bfc42`.

Verdict: **PARTIAL**. The checks that ran passed. Browser coverage and a clean-tree run remain open. No push or deployment is authorized.

## 2. Verdict

**PARTIAL.**

## 3. Candidate identity

| Item | Required | Verified before tests |
|---|---|---|
| Branch | `rca/shared-regression-recovery` | Same |
| HEAD | `53bfc42598d9a72c812c661d0b404ff41ac029c0` | Same |
| Subject | Update Sales Contact Management and Enhance Access Control | Same, Anurag Mohanan |
| Parent | `dd70117aaf769fb0b475689987178ad8656a764f` | Same |
| Ahead / behind | 17 / 0 | 17 / 0 |
| Index | Empty | Empty |

`git diff --name-status dd70117..HEAD` contains only:

- `docs/PROSOHM_GATE_2_8_STAGED_DIFF_REVIEW.md` (added)
- `docs/PROSOHM_GATE_2_8R_COMMITTED_CANDIDATE_REVIEW.md` (added)

Application source in the commit is unchanged from `dd70117`.

After the runs, HEAD was still `53bfc42` and the index was still empty.

## 4. Environment safety verification

`tests/conftest.py` builds its own engine with `sqlite://` and `StaticPool`. API tests override `get_db` and `SessionLocal` to that engine.

`TestClient` still enters the FastAPI lifespan, and the lifespan uses the process `DATABASE_URL` engine from `app/db/session.py`. The existing shell value names `protrack.db`. Leaving that value in place would let startup schema steps and seeds touch the development file.

For every pytest command, the process `DATABASE_URL` was set to a new file under the user temp directory, and `PROTRACK_FX_LIVE` was set to `0` so startup would not call the live rate service. Both variables were restored after each command. The restored `DATABASE_URL` again names `protrack.db`. `PROTRACK_PHASE4` was left as a one-character value that is not `migrate-lab`.

`PROTRACK_RUN_PG_LOADER` was unset. `PROTRACK_APP_DATABASE_URL` was set. The PostgreSQL tests skip unless `PROTRACK_PHASE4` is exactly `migrate-lab`, so they did not connect.

No production host was used. No Alembic command was run.

## 5. Lab migration tests

Command, from the repository root, after pointing that process at a temp SQLite file:

`python -m pytest tests/test_phase4_lab_guard.py` (included in the targeted command below)

Result inside the targeted run: the module’s tests passed. The targeted total is 99 passed, 0 failed, exit 0, 181.32 seconds.

These tests replace `create_engine` and expect a refusal. They do not migrate a database. The PostgreSQL lab modules were not executed; they skipped in the full suite.

Temp file for this targeted run: `C:\Users\anumoh\AppData\Local\Temp\protrack_gate29_20261202093615.db`

## 6. Regression tests

Included in the same targeted command:

- `tests/test_historical_timesheet_import.py` (duplicate-week handling)
- `tests/test_finance_quote_pdf_import.py`
- `tests/test_finance_wave1_closeout.py` (receivables aging and quote PDF)
- `tests/test_prosohm_quote_pdf_import.py` (date parsing)
- `tests/test_fixed_resource_overhead.py` (gross profit)
- `tests/test_connected_protrack_wave45.py`
- `tests/test_shift_aware_allocation.py`
- `tests/test_tenant_context.py`

99 passed, 0 failed, 522 warnings, 181.32s, exit 0. Warnings are existing deprecation notices (`datetime.utcnow`, Starlette `TestClient`). No assertion was changed.

The synthetic invoiced-ledger tests live in other modules, including `tests/test_quote_invoicing_notifier.py`. They were not in the targeted list. They ran as part of the full suite, which had 0 failures.

## 7. IT spreadsheet import tests

`tests/test_it_data_import.py` was in the targeted command and passed, including `test_assets_analyze_first_10_preserves_source_ids` and `test_assets_commit_and_rollback_batch_only`.

The fixture is the repository spreadsheet used by that module. The test engine is in-memory SQLite. It does not write the development IT inventory. This is the first execution of that module recorded in Gates 2.7 through 2.9.

## 8. Full backend suite

Command: `python -m pytest -q --tb=line`

Process database: `C:\Users\anumoh\AppData\Local\Temp\protrack_gate29_full_20261202094007.db`

`PROTRACK_FX_LIVE=0` for that process only.

Result: **1550 passed, 17 skipped, 0 failed, 9467 warnings, 3363.16s (56 minutes 3 seconds), exit 0.**

A follow-up of the PostgreSQL and loader modules, also on a temp SQLite file, accounted for 16 of the skips:

- `PROTRACK_PHASE4=migrate-lab` and a loopback lab URL are required: RLS coverage and RLS runtime
- `PROTRACK_PHASE4` is not `migrate-lab`: phase 4 workflow, RLS matrix, tenant context
- `PROTRACK_RUN_PG_LOADER` is not set: SQLite-to-PostgreSQL loader

That follow-up was 4 passed, 16 skipped, 0.63s. The full-suite quiet log did not name the 17th skip. It was not re-run for 56 minutes to print one reason.

Temp file for the follow-up: `C:\Users\anumoh\AppData\Local\Temp\protrack_gate29_skipcheck.db`

## 9. Frontend build

Command, in `frontend`: `npm run build`

Script: `tsc -b && vite build`

Result: exit 0. Typecheck completed and Vite reported `built in 1.22s`.

npm printed: `Unknown env config "devdir"`. Vite printed `IMPORT_IS_UNDEFINED` warnings from `@mui/x-virtualizer` for `isFirefox` and `isJSDOM` in its own package. No missing project import and no type error stopped the build.

The output directory `frontend/dist/` is gitignored. The build did not upload or deploy. No production service was configured as a target.

## 10. Playwright

**NOT RUN.**

`frontend/playwright.config.ts` starts `uvicorn app.main:app` on `127.0.0.1:8000` and reuses an existing server outside CI. `frontend/e2e/global-setup.ts` runs `scripts/create_admin_user.py` unless `E2E_SKIP_ADMIN_ENSURE=1`. That script uses the process database, which is `protrack.db`. Running Playwright would write an admin user into the development database or into a server already bound to it.

## 11. Exact commands executed

1. Git identity and `git diff dd70117..HEAD` (read-only).
2. Targeted pytest of the ten modules listed in sections 5–7. Exit 0. 99 passed.
3. `python -m pytest -q --tb=line`. Exit 0. 1550 passed, 17 skipped.
4. Follow-up pytest of the PostgreSQL and loader modules with `-rs`. Exit 0. 4 passed, 16 skipped.
5. `npm run build` in `frontend`. Exit 0.

Python was `C:\ProgramData\miniconda3\python.exe`. Each pytest process used its own temp SQLite URL and `PROTRACK_FX_LIVE=0`, then the previous values were restored.

## 12. Test counts and results

| Check | Result |
|---|---|
| Lab guard plus regression, IT import, allocation, tenant modules | 99 passed, 0 failed, 181.32s |
| Full backend suite | 1550 passed, 17 skipped, 0 failed, 3363.16s |
| Frontend `tsc` and Vite build | Exit 0, built in 1.22s |
| Playwright | Not run |

## 13. Tests skipped and reasons

Full suite: 17 skipped, 0 failed.

16 skips are the lab and loader opt-ins listed in section 8. They were skipped so that no lab migration and no loader connection would run. One further skip was not named by the quiet full-suite output.

Playwright was not started, for the reason in section 10.

## 14. Validation limitations

- Results include the unstaged working tree: finance totals, inactive-customer filtering, delete-conflict handling, and `CustomersPage.tsx`. A clean `53bfc42` checkout was not tested. The tree was not stashed or cleaned.
- Playwright and any browser check of analytics, HR, and sales navigation were not run.
- PostgreSQL lab behavior was not executed. The skip conditions were exercised.
- The live FX call was disabled for the pytest processes (`PROTRACK_FX_LIVE=0`).
- Deprecation warnings were not treated as failures.

## 15. Candidate integrity verification

- HEAD remains `53bfc42598d9a72c812c661d0b404ff41ac029c0`.
- The index is empty.
- No source file was edited.
- No file was staged.
- `PROTRACK_PHASE4` was not changed.
- The development `protrack.db` was not used as the pytest `DATABASE_URL`.
- No production environment was accessed.
- Temp SQLite files were left in the user temp directory and were not deleted:
  - `protrack_gate29_20261202093615.db`
  - `protrack_gate29_full_20261202094007.db`
  - `protrack_gate29_skipcheck.db`
- `frontend/dist/` was produced by the build and is gitignored.

Unstaged paths are the same deferred and excluded set as before this gate, plus this report.

## 16. Stale action plan reference

Not corrected.

- File: `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`
- Section: Gate 2, Acceptance, first bullet
- Current text: “One commit hash is named. Not met. HEAD remains `c7aafad77d924d17b07ed03570ace05ca7f404cd`, and the release changes are still uncommitted. A commit needs a separate approval.”
- Proposed correction, for a later documentation edit: name the current HEAD `53bfc42598d9a72c812c661d0b404ff41ac029c0`, and stop saying that the release changes are still uncommitted. Do not describe that hash as deployed or as Gate 3 approval.

## 17. Remaining release blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 remain open. Gate 3 stays blocked. Groups D, E, and F and `CustomersPage.tsx` are still unstaged. Playwright was not run. This validation does not accept a release hash.

## 18. Recommended next gate

Owner review of this evidence. A later browser gate can run only if `E2E_SKIP_ADMIN_ENSURE=1` and the API process is given a disposable database, not `protrack.db`. The action-plan sentence can be corrected in a separate documentation change. Neither step is authorized by this report.

## Safety confirmation

- No commit, amend, push, merge, tag, deploy, reset, clean, stash, discard, stage, or unstage.
- No source edit and no action-plan edit.
- No migration and no production access.
- `PROTRACK_PHASE4` unchanged.

Stop. Wait for an explicit next instruction.
