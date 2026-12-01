# Gate 2 release preparation report

Date: 1 December 2026. Developer environment only.

Gate 2 status: **PARTIAL**

Release recommendation: **NOT READY**. This report does not authorize Gate 3 or a deployment.

## 1. Executive summary

The current branch and its uncommitted work were left intact. No commit, tag, push, or new branch was created, because a commit was not approved and a branch from HEAD would omit the uncommitted release work.

Documentation now matches the code on databases: SQLite is the development and test path, and production or staging must be PostgreSQL at Alembic head. The admin security page no longer has a hardcoded internal-release flag. The frontend production bundle was built. The backend suite ran: 1538 passed, 19 failed, 6 skipped. Those failures were not edited. Backup and restore were not executed. Production was not opened.

## 2. Release baseline

| Item | Value |
| --- | --- |
| Branch | `rca/shared-regression-recovery` |
| Upstream | `origin/rca/shared-regression-recovery` |
| HEAD | `c7aafad77d924d17b07ed03570ace05ca7f404cd` |
| Ahead / behind | 14 ahead, 0 behind |
| Tags | None |
| Working tree | Dirty |

The 14 commits are the sales, authentication, tenant, reporting, and currency commits listed by `git log origin/rca/shared-regression-recovery..HEAD`. They are not a complete usability release by themselves. Stages 1–3 documents and the workforce workspace files are already in HEAD. Stages 4–6, the customer and finance edits, and the Gate 1 documents are in the working tree.

This branch is the only release line in use. No other branch was judged to be the release branch.

## 3. Baseline preservation strategy

The dirty tree is the candidate. Creating another branch at HEAD would not contain the uncommitted files. `git stash`, reset, or a worktree copy would risk separating that work from the branch the owner is using. Those operations were not run.

The required next Git action, and it is not done here, is an explicit approval to commit this scope onto a release-candidate branch. Until that approval, the traceable baseline is HEAD plus the inventory in this report. Git history was not rewritten.

## 4. Release scope

### Category A — intended release changes

Uncommitted application changes from the completed usability and integrity work:

- Finance currency totals and the management ledger exclusion when a quote has no locked rate.
- Customer archive and delete guards, including the 409 response when a delete hits a foreign key.
- Projects, Workforce, Analytics, HR, and Sales workspace navigation and the shared view switch.
- Planning-board card fields in `frontend/src/types/Ai.ts`.
- The small planning-board test expectation update.

### Category B — regression fixes

The customer delete guard and the currency exclusion are the regression fixes inside Category A. No separate experimental fix was found.

### Category C — documentation

Stage 4, 5, and 6 audits and reports, the Gate 1 audit and action plan, and this Gate 2 report. Stage 1–3 documents are already tracked at HEAD.

### Category D — excluded

- `app/api/v1/__pycache__/router_factory.cpython-313.pyc`
- `sync.ffs_db`
- `frontend/dist/`, which the production build wrote and `.gitignore` already excludes

These must not be committed with the candidate.

## 5. Changes made in Gate 2

- `deploy/README.md` and `.env.example` now describe the same database rules as `security_config_problems()` and `schema_guard.py`.
- `frontend/.env.example` and `frontend/.env.production.example` say RC5.
- `GET /api/v1/system/security-policy` returns `is_internal_release()` instead of a constant true. The environment default was not changed.

No feature, permission rule, calculation, or schema module was rewritten.

## 6. RR-01

Still open. The bytes to deploy are not one commit. Existing work is preserved. A release candidate name is recorded in section 17 as a working-tree label, not as a Git tag.

## 7. RR-02

### How startup works

`uses_startup_schema_sync` is true only when the engine dialect is SQLite. On that path, startup calls `Base.metadata.create_all` and then the ordered `startup_steps` list in `app/main.py`. That list runs before the API is considered started, and it runs on every SQLite process start. The steps are the phase modules plus earlier helpers in `app/db/schema_sync.py`. A pattern count in `app/main.py` found 133 named step tuples. The phase files on disk are about 113. The list in `main.py` is the execution order.

On PostgreSQL, that list is empty. `assert_postgres_schema_ready` reads `alembic_version` and requires `006_operational_evidence`. It does not create or alter tables. Alembic `001_r1_baseline` creates tables from the current models and refuses SQLite. Later revisions through `006_operational_evidence` are also PostgreSQL-only. Downgrade is refused.

### What the steps do

Most steps add columns, tables, or indexes if they are missing. Some SQLite steps rebuild a table by copying rows and then dropping the old table. `ensure_timesheet_entry_hours_constraint` and the placeholder-project rebuild do that. `phase27` can insert seed exchange rates. Later seed calls write engineering streams and project templates. Live FX refresh can write rates when that feature is enabled. These are data writes, not only DDL.

The copy-and-drop steps are destructive to the old table object. They are written to run only when the SQLite table still has the legacy shape. A failure in the middle of one of those steps can leave a renamed or missing table. Each step is wrapped in its own try block. Failures are logged, and the process still starts. That is a partial-migration risk.

The steps are idempotent only when each one checks for the current shape before altering. That was confirmed for the two rebuilds that were read. It was not proved for all 113 modules. This gate did not convert them to Alembic.

### Risks that remain

Missing columns on a PostgreSQL database that was not migrated to the current models. A SQLite database that started despite a failed step. Data backfills that differ from a fresh `create_all`. No rehearsed comparison between a SQLite file and Alembic head. Rollback of a half-applied SQLite step is a file restore, not a downgrade.

No change was made to this mechanism. A fail-closed startup, or a single migration history, needs a separate approved proposal. RR-02 stays a release blocker.

The isolated suite does run these SQLite steps against an in-memory database. That is evidence that a fresh SQLite schema can be built. It is not evidence about an existing populated file, and `protrack.db` was not opened.

## 8. RR-03

Supported configurations, as the code already enforced:

- Development and test may use SQLite. Startup schema sync runs.
- Any other `PROTRACK_ENV`, including production and staging, refuses SQLite, refuses the migration and bootstrap roles, and does not run startup schema sync.

`deploy/docker-compose.yml` remains a local development stack. It sets `PROTRACK_ENV=development` and `INTERNAL_RELEASE=true`, then runs Alembic as the migration role before Uvicorn. It was not started. It is not a production template.

The documentation contradiction is corrected. The live host engine is still unknown, so a deployment is still blocked until that engine is confirmed without changing it.

## 9. RR-04

Not verified. The procedure for Gate 3 is now in the action plan.

Backup copies only the database into `Backups/`. Uploads are a separate directory and are not in that copy. There is no retention or encryption in the service. PostgreSQL restore uses `pg_restore --clean` and does not take its own safety copy. SQLite restore copies the current file to `pre_restore_*.db` first. Admin permission is required. None of this was executed.

## 10. RR-05

`INTERNAL_RELEASE` defaults to true. It makes `effective_must_change_password` return false, so a stored must-change flag is not enforced. It also lowers the security score by 10. It does not change module permissions or which database opens. Production and staging startup refuse the flag. The developer default was not changed. The host value is unknown.

The security-policy endpoint had been hardcoded to report internal release mode even when the flag was false. The admin screen uses that field for its label. It now reports the real flag. The session timeout in that same response is still the constant 480, which was left unchanged.

CORS is an explicit origin list with credentials. Methods and headers are `*`. The default list is localhost plus `PROTRACK_FRONTEND_URL`. A wildcard origin is not the default. An operator can still set one. That was not changed.

Uploads are not a public static route. The cap is `PROTRACK_MAX_UPLOAD_BYTES` (25 MB unless set). Import paths must stay under the configured roots. The directory must persist across restarts, and a backup that omits it loses files. No upload was modified.

Secrets in `.env` were not read. Example files contain placeholders. The development signing key remains in source, and production startup is still written to refuse it. Whether the host is set correctly is unresolved. RR-05 stays open.

## 11. RR-06

| Command | Result |
| --- | --- |
| `npx tsc -p tsconfig.app.json --noEmit` | Exit 0. |
| `npm run lint` | Exit 1. 155 errors, 57 warnings. Existing React hook and assignment findings across the app, including IT pages. Not modified. |
| `npm run build` | Exit 0. Vite reported `built in 1.23s`. MUI printed `isJSDOM` import warnings from `node_modules`. |
| `pytest tests -q --tb=line` | 1538 passed, 19 failed, 6 skipped, 9467 warnings, 3639.69s. |
| Playwright | Not run. Setup rewrites the developer admin unless skipped, and the earlier resource-planning spec has two strict-mode failures. |
| PostgreSQL lab | Ran, because `PROTRACK_PHASE4` was already set. See the side effect below. |

The 19 failures, with the one-line cause recorded by pytest:

| Test | Cause |
| --- | --- |
| `test_quote_extract_reports_ocr_unavailable_for_scanned_pdf` | `extract_prosohm_quote_text` is missing |
| `test_extract_quote_pdf_does_not_create_quote` | same missing attribute |
| `test_quote_pdf_extract_previews_then_confirm_creates` | same missing attribute |
| `test_template_lookup_and_fy_start_available_to_report_viewers` | tenant context was not set |
| `test_receivables_ages_unpaid_invoice_into_bucket` | expected `31_60`, got `aging_unavailable` |
| `test_receivables_drops_settled_quote_and_ages_old_invoice` | expected `90_plus`, got `aging_unavailable` |
| `test_team_salary_includes_non_primary_billable_when_no_primary_home` | expected 90000, got 0 |
| `test_duplicate_week_skip` | expected 1, got 0 |
| `test_assets_commit_and_rollback_batch_only` | assertion false |
| `test_authenticated_workflows_on_postgresql` | subprocess assertion failed |
| `test_rls_matrix_covers_every_tenant_table` | unexpected table names |
| three `test_pg_rls_runtime` tests | revision count 202 versus 195, and `parent_customer_id` missing on the lab `customers` table |
| `test_parse_prosohm_quote_golden_text` | date `2026-04-10` versus `10/04/2026` |
| `test_is_invoiced_yes_no_and_revenue_date` | expected false, got true |
| `test_quote_invoiced_date_set_and_clear` | expected false, got true |
| two shift-aware allocation tests | missing tenant context instead of a 409 conflict |

Assertions were not weakened. These stay release evidence, not a cleaned suite.

Because `PROTRACK_PHASE4` was set, `tests/pg_phase4_support.py` ran `alembic upgrade head` on local `protrack_phase4` at `127.0.0.1:54329`. That helper refuses `protrack_empty` and does not drop a database. It is not the production host. The shell `DATABASE_URL` scheme is SQLite and does not point at the production address. `protrack.db` was not opened by this gate. The lab upgrade is a side effect of running the suite with that variable already set, and it is recorded because this gate was not supposed to migrate a database. No downgrade was run.

## 12. RR-11

Isolated finance coverage that passed includes the currency rollup file from Gate 1, customer lifecycle, and the broader finance modules that are not in the failure list. The suite exercises awarded and invoiced totals, missing conversion rates, and customer links on the in-memory database.

Failures that still block finance sign-off are the receivables aging results, the quote PDF import attribute, the golden quote date format, and the invoiced-date assertions. Those are existing tests against isolated data. They were not “fixed” by changing expectations.

No live quote, invoice, payment, or customer row was read or written. Live finance sign-off remains pending.

## 13. Testing and validation

Commands and results are in section 11. Warnings are mostly `datetime.utcnow` deprecations. The frontend bundle exists under `frontend/dist/` and is gitignored. Browser workflows were not repeated in this gate.

## 14. Files changed

- `deploy/README.md`
- `.env.example`
- `frontend/.env.example`
- `frontend/.env.production.example`
- `app/api/v1/system.py`
- `docs/PROTRACK_RELEASE_READINESS_AUDIT.md`
- `docs/PROTRACK_RELEASE_READINESS_ACTION_PLAN.md`
- `docs/PROTRACK_GATE_2_RELEASE_PREPARATION_REPORT.md`

`frontend/dist/` was generated. It is not a source change.

## 15. Known issues

- Dirty tree and no tag.
- SQLite startup continues after a failed schema step.
- PostgreSQL and SQLite are still two schema paths.
- 19 backend failures.
- ESLint does not pass.
- Playwright was not run.
- Admin session timeout in the security-policy payload is still a constant.
- The local Phase 4 lab was upgraded by the test helper.

## 16. Remaining release blockers

RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11. RR-03 is documented, and deployment stays blocked until the host database engine is confirmed. RR-07 and RR-08 still need a written acceptance if they remain.

## 17. Release candidate identification

| Field | Value |
| --- | --- |
| Name | `protrack-rc5-gate2-working-tree` |
| Git object | None. Not committed and not tagged. |
| Branch | `rca/shared-regression-recovery` |
| Starting commit | `c7aafad77d924d17b07ed03570ace05ca7f404cd` |
| Included commits | The 14 commits ahead of origin, plus the uncommitted Category A and C files if an owner later commits them. |
| Excluded | Category D. |
| Version labels | API default 1.0.0 / RC5. Frontend package `1.0.0-rc5`. |
| Build | Frontend production build passed. |
| Tests | 1538 passed, 19 failed, 6 skipped. Lint failed. |
| Database assumption | Developer SQLite with startup sync. A production boot, as the code stands, is PostgreSQL at `006_operational_evidence` with `INTERNAL_RELEASE` false and real secrets. |
| Deployment assumption | Not selected. Docker Compose in the repo is a development stack. The current host procedure was not verified. |

Release notes for this working tree: currency totals omit quotes with no locked rate, customer delete is blocked when history exists, and Projects, Workforce, Analytics, HR, and Sales use the consolidated navigation from Stages 2–6. Quotations stay outside the Sales switcher.

## 18. Recommendation for Gate 3

Do not start Gate 3 until an owner approves a commit of Category A and C, and accepts that backup, restore, and the 19 failures are still open. Gate 3, when approved, copies a non-production database and the upload directory, proves restore, and does not touch production.

Production was not accessed. `protrack.db` was not accessed. Nothing was deployed. Nothing was committed, pushed, merged, or tagged.
