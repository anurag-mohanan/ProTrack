# ProTrack Gate 2.10 — Clean candidate validation

Date: 2 December 2026. The primary checkout was not reset, cleaned, stashed, or committed. This report does not authorize a push, merge, or deployment.

## 1. Executive summary

The authorized commit was checked out in a separate detached worktree. That worktree started clean and did not contain `protrack.db`. Backend tests used a temporary SQLite file. Live exchange-rate calls were off for those processes. `PROTRACK_PHASE4` was not changed.

The same targeted modules as Gate 2.9R passed: 99 passed, 0 failed. The frontend production build succeeded after `npm ci` from the lockfile. Playwright was not run.

The full suite on the clean commit did not match Gate 2.9R. Result: **1547 passed, 3 failed, 17 skipped**. The three failures are committed tests whose behavior is only present in the unstaged primary-tree edits for inactive customers, delete blocking, and incomplete currency totals. Gate 2.9R passed those tests because it imported that unstaged code.

Verdict: **PARTIAL**.

## 2. Verdict

**PARTIAL.**

## 3. Authorized commit identity

| Item | Value |
|---|---|
| Branch in the primary checkout | `rca/shared-regression-recovery` |
| HEAD | `53bfc42598d9a72c812c661d0b404ff41ac029c0` |
| Subject | Update Sales Contact Management and Enhance Access Control |
| Author | Anurag Mohanan |
| Parent | `dd70117aaf769fb0b475689987178ad8656a764f` |
| Ahead / behind | 17 / 0 |
| Primary index | Empty |

HEAD matched the authorized candidate before any test. It was still that hash after the runs.

## 4. Temporary worktree location

`C:\Users\anumoh\AppData\Local\Temp\protrack-gate210-53bfc42`

Created with `git worktree add --detach` at `53bfc42598d9a72c812c661d0b404ff41ac029c0`. It was not removed.

## 5. Worktree cleanliness verification

Immediately after creation, `git status --porcelain` was empty and `protrack.db` was absent. HEAD was the authorized hash.

After pytest, the worktree HEAD was unchanged. No `.py` or frontend source file was edited. Pytest did rewrite tracked generated files that were already in the commit:

- `docs/IT_IMPORT_RESULT.md`: the generated timestamp changed to `2026-12-02T06:44:41.058964Z`. The source line still says `accounts.xlsx`.
- `data/health_history.json`: 9 lines added.
- Several `__pycache__` bytecode files that are already tracked.

Those worktree edits were left in place. They were not copied back to the primary checkout.

## 6. Environment safety evidence

The primary shell `DATABASE_URL` names `protrack.db`. Each pytest process replaced that variable with a new file under the user temp directory and set `PROTRACK_FX_LIVE=0`, then restored both. `PROTRACK_PHASE4` was not `migrate-lab` and was not changed. `PROTRACK_RUN_PG_LOADER` stayed unset.

The worktree did not receive a copy of `protrack.db`. No Alembic command was run. No production host was used.

PostgreSQL lab tests skipped because the opt-in flag was absent. The loader tests skipped because `PROTRACK_RUN_PG_LOADER` was unset.

## 7. Backend validation results

Targeted command, from the worktree, on `protrack_gate210_targeted.db`:

`python -m pytest tests/test_phase4_lab_guard.py tests/test_historical_timesheet_import.py tests/test_it_data_import.py tests/test_finance_quote_pdf_import.py tests/test_finance_wave1_closeout.py tests/test_prosohm_quote_pdf_import.py tests/test_fixed_resource_overhead.py tests/test_connected_protrack_wave45.py tests/test_shift_aware_allocation.py tests/test_tenant_context.py -q --tb=line`

**99 passed, 0 failed, 522 warnings, 169.56s, exit 0.**

That set covers the lab guards, duplicate-week import, IT spreadsheet import, quote PDF, date parsing, receivables aging, gross profit, allocation, and tenant context. The IT import tests use the in-memory test engine, not the development inventory.

Full suite, on `protrack_gate210_full.db`:

`python -m pytest -q --tb=line`

**3 failed, 1547 passed, 17 skipped, 9467 warnings, 3168.55s (52 minutes 48 seconds), exit 1.**

The three failures, re-run with a short traceback on `protrack_gate210_rerun.db`:

| Test | Evidence | Meaning on this commit |
|---|---|---|
| `tests/test_customer_lifecycle.py::test_archive_leaves_the_default_list_and_stays_searchable` line 37 | An archived customer is still in the default list. `assert False` | The committed customer list does not hide inactive rows. That filter is only in the unstaged primary `app/crud/customer.py`. |
| `tests/test_customer_lifecycle.py::test_delete_is_blocked_when_a_sales_profile_or_quote_exists` line 78 | `can_delete` is `True` | The committed delete check does not block this case. That behavior is only in the unstaged primary delete-conflict files. |
| `tests/test_finance_currency_rollup.py::test_customer_and_project_summaries_use_locked_inr` line 169 | `awarded_inr` is `Decimal('0.00')`, the test requires `None` | The committed total uses zero when no rate is locked. The `None` / incomplete total is only in the unstaged primary finance files. |

No test or source file was edited to change these results.

## 8. Frontend build results

In the worktree `frontend` directory:

1. `npm ci` — exit 0. 281 packages added from `package-lock.json`. npm reported 22 existing dependency vulnerabilities and the `devdir` config warning. Versions were not changed. `npm audit fix` was not run.
2. `npm run build` (`tsc -b && vite build`) — exit 0. Vite reported `built in 788ms`.

No missing project import and no type error stopped the build. Vite printed `IMPORT_IS_UNDEFINED` warnings inside `@mui/x-virtualizer` for `isFirefox` and `isJSDOM`, and a chunk-size warning for bundles larger than 500 kB. Output stayed in the worktree `frontend/dist/`. Nothing was uploaded.

## 9. Playwright assessment

**NOT RUN.**

`frontend/e2e/global-setup.ts` runs `scripts/create_admin_user.py` unless `E2E_SKIP_ADMIN_ENSURE=1`. That script opens `SessionLocal()`, which uses the process `DATABASE_URL`. With the default shell value, that is `protrack.db`, and the script resets the admin user there.

`playwright.config.ts` sets `reuseExistingServer` unless `CI` is set, so a normal run can attach to an API already listening on `127.0.0.1:8000`.

A process-only `DATABASE_URL` pointed at a temp file, plus `CI=1`, would avoid `protrack.db` and avoid an existing server. The admin script still runs before the API lifespan creates tables, so that isolated command is not a reliable browser run without changing the setup. This gate did not change Playwright or application code, and it did not start Playwright.

A later task can add a disposable-database setup that creates the schema before the admin script, refuses `protrack.db`, and does not reuse a server on port 8000.

## 10. Exact commands executed

From the primary repository, read-only identity checks, then:

`git worktree add --detach C:\Users\anumoh\AppData\Local\Temp\protrack-gate210-53bfc42 53bfc42598d9a72c812c661d0b404ff41ac029c0`

From the worktree:

- The targeted pytest command in section 7.
- `python -m pytest -q --tb=line`
- The three-test rerun with `--tb=short`
- `npm ci` and `npm run build` in `frontend`

Python was `C:\ProgramData\miniconda3\python.exe`.

## 11. Test counts and skipped tests

| Run | Passed | Failed | Skipped | Duration |
|---|---|---|---|---|
| Targeted modules | 99 | 0 | 0 | 169.56s |
| Full suite | 1547 | 3 | 17 | 3168.55s |
| Three-test confirmation | 0 | 3 | 0 | about 39s |

The 17 skips match Gate 2.9R: PostgreSQL lab tests require `PROTRACK_PHASE4=migrate-lab` and a loopback allowlisted URL, and the loader tests require `PROTRACK_RUN_PG_LOADER`. Those flags were not set.

## 12. Differences from Gate 2.9R

Gate 2.9R ran in the primary checkout, so pytest imported the unstaged finance, customer, and delete-conflict edits. Its full suite was 1550 passed, 0 failed.

This gate ran the committed tree only. The same suite is 1547 passed and 3 failed. The three failures are the deferred behaviors. The targeted 99 and the frontend build still pass on the clean commit. Playwright remains not run.

## 13. Primary working-tree preservation verification

Primary HEAD is still `53bfc42598d9a72c812c661d0b404ff41ac029c0`. The primary index is empty. The unstaged paths are the same deferred and excluded files as at the start, plus the already untracked Gate 2.9 report. No primary source file was edited. This report is a new untracked file.

## 14. Stale action-plan reference

Not edited.

- File: `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`
- Section: Gate 2, Acceptance, first bullet
- Current text: “One commit hash is named. Not met. HEAD remains `c7aafad77d924d17b07ed03570ace05ca7f404cd`, and the release changes are still uncommitted. A commit needs a separate approval.”
- Proposed replacement: state that the candidate under validation is `53bfc42598d9a72c812c661d0b404ff41ac029c0`, that it is committed, and that a clean-tree run of the full suite failed the three tests in section 7. Do not call that hash approved for Gate 3.

## 15. Remaining release blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 remain open. Gate 3 stays blocked.

The clean candidate fails three committed tests. The implementations those tests expect are still unstaged. Playwright was not run. The worktree now has incidental edits to `docs/IT_IMPORT_RESULT.md` and `data/health_history.json`.

## 16. Recommended next gate

Decide whether those three tests belong in the candidate. If they do, the unstaged customer, delete-conflict, and finance-total changes need their own review before they are staged. If they do not, the committed tests and the committed behavior have to be reconciled. Neither choice is made here.

A browser run still needs a setup that cannot write `protrack.db`.

## Safety confirmation

- Primary checkout was not reset, cleaned, stashed, staged, committed, pushed, merged, tagged, or deployed.
- The action plan was not edited.
- The worktree was not deleted.
- `PROTRACK_PHASE4` was not changed.
- No migration and no production access.

Stop. Wait for an explicit next instruction.
