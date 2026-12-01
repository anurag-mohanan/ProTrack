# Gate 2.1 test safety and release scope

Date: 1 December 2026.

Gate 2.1 status: **PARTIAL**

This is not a release approval, a commit, or a deployment.

## 1. Executive summary

The Gate 2 lab migration happened because any value of `PROTRACK_PHASE4` made `tests/pg_phase4_support.py` run `alembic upgrade head` against `protrack_phase4` on `127.0.0.1:54329`. The helper now refuses to connect unless that variable is exactly `migrate-lab`, the host is loopback, and the database name is on a short allowlist. With the inherited-style value `1`, the lab modules skipped and did not connect.

The 14 failures that use the in-memory SQLite tests were run again and failed the same way. They were not patched. The four PostgreSQL failures were not run again. No persistent database was migrated in this gate. The working tree is still dirty, and a release branch was not created.

## 2. Repository baseline

| Item | Value |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| HEAD | `c7aafad77d924d17b07ed03570ace05ca7f404cd` |
| Ahead / behind | 14 ahead, 0 behind |
| Working tree | Dirty |

## 3. Test environment investigation

`tests/conftest.py` builds `sqlite://` with `StaticPool`. That fixture does not read `DATABASE_URL` and does not open `protrack.db`.

The Phase 4 helper does not read `DATABASE_URL` for its target. The database name `protrack_phase4` and the port `54329` are constants. `PROTRACK_BOOTSTRAP_URL`, if set, replaces only the admin URL. The default admin URL is loopback.

`PROTRACK_PHASE4` was the switch. `pytestmark` skipped the lab modules only when the variable was missing. Any other value, including `1`, ran the tests. The first call then ran Alembic. After Alembic, the helper deleted `DATABASE_URL` from the pytest process environment.

`PROTRACK_APP_DATABASE_URL`, when set, made `test_pg_rls_runtime.py` and `test_pg_rls_coverage.py` connect. Those files do not run Alembic. `PROTRACK_RUN_PG_LOADER` gates the SQLite-to-PostgreSQL loader tests. CI (`.github/workflows/ci.yml`) does not set `PROTRACK_PHASE4`. It runs a small SQLite job and an optional Postgres job against `protrack_test` on localhost.

Playwright `frontend/e2e/global-setup.ts` still rewrites the developer admin account unless `E2E_SKIP_ADMIN_ENSURE=1`. It was not run.

## 4. Root cause of the lab migration

`ensure_phase4_database()` treated a present `PROTRACK_PHASE4` as permission to create the lab database if needed and to run `alembic upgrade head` as `protrack_migrator`. Gate 2 had that variable set in the shell, so the full suite migrated the lab. The shell `DATABASE_URL` was SQLite and was not the migration target. Production was not the target.

## 5. Test safety assessment

Inherited shell variables could select the lab and, for the loader, a bootstrap URL. The helper did not check the host before connecting. Removing `DATABASE_URL` from the parent process could change later tests in the same run. The in-memory suite itself was already isolated. The risk was the opt-in modules, not `conftest.py`.

## 6. Safeguards

Implemented in test code only. Application startup is unchanged.

- `lab_migration_opted_in()` is true only when `PROTRACK_PHASE4` is exactly `migrate-lab`.
- `ensure_phase4_database()` raises before `create_engine` otherwise.
- `assert_lab_target()` rejects a non-loopback host and, when asked, a database name other than `protrack_phase4` or `protrack_test`.
- The Phase 4, RLS, and tenant-context modules use that opt-in. The runtime and coverage modules also require a loopback allowlisted URL.
- The loader's admin connection checks the host before connecting. It still runs only when `PROTRACK_RUN_PG_LOADER` is set.
- The helper no longer deletes `DATABASE_URL` from the test process.

Not implemented: a new application configuration system, a change to CI, or a change to Playwright. A person who sets `PROTRACK_PHASE4=migrate-lab` can still migrate the local lab. That is now an explicit request, not an inherited `1`.

`tests/test_phase4_lab_guard.py` calls the helper with a fake `create_engine`. A missing flag, the value `1`, a remote host, and the database name `protrack` all raise, and the fake engine is not called.

## 7. Release scope inventory

### Category A — intended release changes

Finance services and panels, customer delete and archive behavior, `router_factory.py`, sales allocation active-customer filter, Projects, Workforce, Analytics, HR, Sales, shared headers and the view switch, `frontend/src/types/Ai.ts`, `frontend/e2e/resource-planning.spec.ts`, `tests/test_planning_board.py`, and the new untracked workspace components and `AnalyticsRoute.tsx`.

### Category B — required defect fixes

`app/api/v1/system.py` reports the real internal-release flag. The test-isolation files in section 6.

### Category C — release documentation

Gate 1, Gate 2, and Gate 2.1 documents. Stage 4, 5, and 6 audits and reports. `deploy/README.md`, `.env.example`, `frontend/.env.example`, and `frontend/.env.production.example`.

Stage 1–3 documents are already in HEAD.

### Unresolved, not classified as the release

`data/health_history.json` gained entries. `docs/IT_IMPORT_RESULT.md` has a newer generated timestamp. Neither was an intended edit. Do not include them in a future commit.

## 8. Excluded artifacts

- `sync.ffs_db`
- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `frontend/dist/`
- `data/health_history.json`
- `docs/IT_IMPORT_RESULT.md`

None of these were deleted.

## 9. Failed test triage

Re-run on 1 December 2026 with `PROTRACK_PHASE4=1`. In-memory SQLite only. The same 14 failures returned. The lab modules skipped.

| Test | Class | Evidence |
| --- | --- | --- |
| `test_quote_extract_reports_ocr_unavailable_for_scanned_pdf` | TEST DESIGN | Patches `extract_prosohm_quote_text` on `quote_pdf_import_service`. That name now lives on `prosohm_quote_pdf_parser`. |
| `test_extract_quote_pdf_does_not_create_quote` | TEST DESIGN | Same missing attribute. |
| `test_quote_pdf_extract_previews_then_confirm_creates` | TEST DESIGN | Same missing attribute. |
| `test_parse_prosohm_quote_golden_text` | TEST DESIGN | Parser returned `2026-04-10`. The test expects `10/04/2026`. |
| `test_template_lookup_and_fy_start_available_to_report_viewers` | APPLICATION DEFECT | `MissingTenantContext` from `tenant_filter.py` while serving lookups. Reproduced on SQLite. Not a lab-database failure. |
| `test_receivables_ages_unpaid_invoice_into_bucket` | UNRESOLVED | Code ages by due date and returns `aging_unavailable` when no due date is set. The test expects invoice-age bucket `31_60`. |
| `test_receivables_drops_settled_quote_and_ages_old_invoice` | UNRESOLVED | Same aging result, expected `90_plus`. |
| `test_team_salary_includes_non_primary_billable_when_no_primary_home` | UNRESOLVED | Isolated rollup expected `90000` and got `0`. |
| `test_duplicate_week_skip` | UNRESOLVED | Second historical import did not report one skipped row. |
| `test_assets_commit_and_rollback_batch_only` | UNRESOLVED | Commit result did not satisfy the asset assertions. Isolated SQLite. |
| `test_is_invoiced_yes_no_and_revenue_date` | APPLICATION DEFECT | Patch `is_invoiced: false` returns 200 and leaves `is_invoiced` true. |
| `test_quote_invoiced_date_set_and_clear` | APPLICATION DEFECT | Same clear behavior. |
| two `test_shift_aware_allocation` race tests | APPLICATION DEFECT | Worker threads raise `MissingTenantContext` instead of one 409 and one success. |
| `test_authenticated_workflows_on_postgresql` | DATABASE/SCHEMA ISSUE | Not re-run. Gate 2 failed inside the lab workflow subprocess. |
| `test_rls_matrix_covers_every_tenant_table` | DATABASE/SCHEMA ISSUE | Not re-run. Gate 2 reported unexpected table names. |
| three `test_pg_rls_runtime` tests | DATABASE/SCHEMA ISSUE | Not re-run. Gate 2 saw revision count 202 versus 195 and a missing `parent_customer_id` on the lab. |

No failure was reclassified by editing an assertion.

## 10. Root causes identified

The migration side effect has one cause: a non-specific environment flag. The SQLite failures have separate causes. Three are stale quote-PDF test hooks. Two are tenant context not being present on a request or a worker thread. Two are an invoiced flag that does not clear. The aging, salary, historical-import, and IT-import failures need a product decision before any code change. The PostgreSQL failures are lab schema drift and were not reproduced in this gate.

## 11. Remediation performed

Test isolation only, listed in section 6. No finance, tenant, import, or schema application change. No assertion change.

## 12. Validation results

Command: `python -m pytest` on the guard, the six lab modules, the 14 SQLite failures, `test_finance_currency_rollup.py`, and `test_customer_lifecycle.py`.

Environment: `PROTRACK_PHASE4=1`. That value must not migrate. `DATABASE_URL` in the shell remained SQLite. No Alembic command was run by this gate.

Result: **8 passed, 14 failed, 11 skipped**, 110 warnings, 46.75 seconds. The 11 skips are the lab modules. The 4 guard tests passed. Currency and customer lifecycle tests passed. The 14 SQLite failures match Gate 2.

Limitation: the four PostgreSQL tests were not executed. Playwright was not executed. The full suite was not executed.

## 13. Remaining release blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 remain. The test-selection hole inside RR-06 is closed for the validated configuration. The 14 reproduced failures and the four unrerun PostgreSQL failures still block a clean suite. Live finance sign-off is still open. Backup and restore are still unproved. The tree is still uncommitted.

## 14. Branch and commit preservation

Do not create a release branch yet. A branch at HEAD would omit the uncommitted work. Creating one from a dirty tree without a commit does not make a traceable candidate. Explicit approval to commit Category A, B, and C is still required. Category D stays out. History was not rewritten. Nothing was committed, pushed, merged, or tagged.

## 15. Recommended next gate

Stay on preparation. Do not start Gate 3. The next useful step is an approved commit of the intended scope, then a decision on the tenant-context and invoiced-flag failures. Do not set `PROTRACK_PHASE4=migrate-lab` as part of that work.

## Database access

No connection was made to `protrack_phase4`, `protrack.db`, or production. The guard tests never open a socket. The re-run used in-memory SQLite. No database was modified by this gate.
