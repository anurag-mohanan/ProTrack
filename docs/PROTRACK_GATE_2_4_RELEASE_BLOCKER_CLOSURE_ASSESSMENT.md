# ProTrack Gate 2.4 — Release blocker closure assessment

Date: 1 December 2026. Branch `rca/shared-regression-recovery`. HEAD `c7aafad77d924d17b07ed03570ace05ca7f404cd`. The branch is 14 commits ahead of `origin/rca/shared-regression-recovery` and 0 behind. The working tree is dirty. Nothing was committed, pushed, merged, tagged, or deployed.

This assessment does not make ProTrack release-ready. Gate 3 stays blocked.

## 1. Executive summary

The six open blockers were inspected against the current tree. A release scope can be described, and it is not yet a reproducible baseline because the intended changes are uncommitted on top of `c7aafad`. Schema startup is two different paths: SQLite runs `create_all` plus 139 ordered sync steps and continues after a failed step; PostgreSQL refuses to start unless Alembic is exactly `006_operational_evidence` and does not alter tables. Startup on both engines still seeds data and runs reminder and SLA sweeps.

Backup code copies the database file or runs `pg_dump`. It does not copy uploads. The live backup function was not called, because the process `DATABASE_URL` points at the workspace SQLite file. A separate temporary SQLite file was copied and restored with the same file-copy method. The synthetic row survived. That does not close restore readiness for PostgreSQL or for uploads.

Configuration requirements are written in `.env.example`, `deploy/README.md`, and `app/core/config.py`. The production host was not contacted. The full test suite was not run. Finance sign-off was not given. A reviewer checklist is in section 10.

None of RR-01, RR-02, RR-04, RR-05, RR-06, or RR-11 is closed.

## 2. Gate 2.4 verdict

**PASS** for the assessment. The evidence is enough to choose the next gate. It is not approval to deploy.

Gate 3 remains **blocked**. Its prerequisites are an approved commit of the classified scope, a non-production PostgreSQL database at Alembic head, and a backup and restore of that copy including uploads. Those were not demonstrated.

## 3. Branch, HEAD, and working tree

| Item | Evidence |
|---|---|
| Branch | `rca/shared-regression-recovery` |
| HEAD | `c7aafad77d924d17b07ed03570ace05ca7f404cd` |
| Upstream | `origin/rca/shared-regression-recovery` |
| Ahead / behind | 14 / 0 |
| Working tree | Dirty. Modified tracked files and untracked files. Nothing was reset, cleaned, or stashed. |
| `PROTRACK_PHASE4` | `1`. Not `migrate-lab`. |
| `DATABASE_URL` | Scheme `sqlite`. The production host string is absent. The value is not recorded here. |

The 14 commits already on the branch, and not only in the dirty tree, are sales, tenant, reporting, and currency work ending at `c7aafad` (“Enhance Currency Conversion and Reporting Features”). The usability stages and Gates 2 through 2.3 are uncommitted.

## 4. Safety verification

- No production host was contacted. `192.168.20.254` was not used.
- `create_database_backup` and `restore_database_backup` were not called. They use the process `DATABASE_URL` and would copy or overwrite the workspace database.
- Alembic was not run. `alembic/env.py` reads `DATABASE_URL`, and revision `001_r1_baseline` raises if the engine is not PostgreSQL.
- The lab migration flag was not set.
- The backup experiment used a new temporary directory and a synthetic table only.
- No secret value is copied into this report.

## 5. RR-01 — Release baseline and Git scope

**Status: PARTIAL.** A scope can be named. An approved baseline does not exist.

### Committed baseline

HEAD `c7aafad` is a real commit and is reproducible by itself. It is 14 commits ahead of the remote. It does not contain Stages 1–6 or the Gate 2.x fixes. Releasing HEAD alone would omit the work this programme has been validating.

### Intended application changes (uncommitted)

- Usability stages: shared headers, workforce switch, analytics, HR, and sales navigation. Frontend pages and `frontend/src/components/hr/`, `frontend/src/components/sales/`, `frontend/src/routes/AnalyticsRoute.tsx`, `frontend/src/components/projects/ProjectWorkspaceViewSwitch.tsx`.
- Gate 2.2: `app/api/v1/settings.py` (public settings tenant), `app/services/finance/quote_import_service.py` (legacy invoice clear), `tests/test_shift_aware_allocation.py` (thread context).
- Gate 2.3: `app/schemas/historical_timesheet_import.py`, `app/services/historical_timesheet_import_service.py`, `app/services/it_asset_service.py`, `app/services/it_data_import_service.py`, `app/services/it_master_data_service.py`.
- Release support already in the dirty tree: `app/api/v1/system.py`, `deploy/README.md`, `.env.example`, `frontend/.env.example`, `frontend/.env.production.example`. Gate 2.4 corrected the greenfield PostgreSQL steps in `deploy/README.md` so they match `schema_guard.py`.

### Intended tests

- `tests/test_phase4_lab_guard.py` and the Phase 4 skip-condition edits.
- Quote PDF, receivables, salary, historical import, and allocation tests updated in Gates 2.2 and 2.3.
- `tests/test_planning_board.py` and `frontend/e2e/resource-planning.spec.ts` need a review before they are treated as release scope. They were not part of the Gate 2.3 failure set.

### Intended documentation

Untracked gate and stage reports under `docs/PROTRACK_*` and `docs/STAGE_*`, plus the audit and action plan. They belong with the release record. They are not a substitute for the commit.

### Exclude from the release commit

| Class | Paths |
|---|---|
| Generated | `data/health_history.json`, `docs/IT_IMPORT_RESULT.md`, `app/api/v1/__pycache__/router_factory.cpython-313.pyc`, `frontend/dist/` |
| Local tool | `sync.ffs_db` |
| Ignored databases and uploads | `*.db`, `Backups/`, `uploads/` |
| Secrets | `.env` is gitignored. It was not staged. Example files are tracked and contain placeholders only. |
| Migration workbooks | `docs/migration-sources/*.xlsx` is gitignored. The IT test reads a local copy. Do not add those workbooks to the release commit. |

### Needs further review before a commit

`app/api/v1/router_factory.py`, `app/crud/customer.py`, `app/services/finance/dashboard_service.py`, `app/services/finance/fy_turnover_service.py`, `app/services/finance/receivables_service.py`, `app/services/management/business.py`, `app/services/master_data_delete_service.py`, `app/services/sales_allocation_service.py`, `frontend/src/types/Ai.ts`, and `frontend/src/utils/permissions.ts`. These are dirty and were not the Gate 2.3 fixes. They may be stage or currency work. An owner has to accept them file by file.

### Reproducibility

The working tree is not a release baseline. Two checkouts of `c7aafad` do not contain this programme. A baseline exists only after the owner commits the accepted files and names that hash. This gate did not create that commit or a release branch.

## 6. RR-02 — Schema synchronization

**Status: OPEN.** The architecture is now counted and located. It was not redesigned, and it is not safe to call one schema path.

### Inventory

- `app/db/` contains 114 `*schema_sync*.py` modules, including `schema_sync.py`.
- SQLite startup in `app/main.py` runs `Base.metadata.create_all` and then **139** named steps. The extra steps are functions inside `schema_sync.py` and related modules, not 139 separate files.
- Alembic revisions, in order: `001_r1_baseline` → `002_auth_lookup` → `003_tenant_bind` → `004_restrict_bind` → `005_cutover_review` → `006_operational_evidence`. Each `upgrade()` raises unless the dialect is PostgreSQL. Each `downgrade()` raises and tells the operator to restore a backup. `001` states that an earlier downgrade dropped every table.

### Paths

| Environment | Schema path |
|---|---|
| Development and test, SQLite | Startup `create_all`, then the 139 steps, then seeds. A failed step is logged. The API still starts. |
| Tests | `tests/conftest.py` uses in-memory SQLite and the same startup path. It does not open `protrack.db`. |
| Production and staging, PostgreSQL | `uses_startup_schema_sync` is false. `assert_postgres_schema_ready` reads `alembic_version` and requires exactly `006_operational_evidence`. Startup does not create or alter tables. |
| Migration | `alembic upgrade head` with the migration role, before the API starts. Not run in this gate. |

`deploy/README.md` previously said a greenfield API start “fills remaining columns” with phase sync. That sentence contradicted `schema_guard.py`. It was corrected in this gate. Phase sync does not run on PostgreSQL.

### What still runs on PostgreSQL startup

After the version check, startup still executes, and logs rather than stops on failure:

- Engineering stream, task type, and project template seeds.
- Optional live FX refresh.
- Due lifecycle, compensation, and offboard sweeps.
- Prosohm tenant and feature-flag seeds.
- Uninvoiced and unpaid quote reminders.
- Ticket SLA policy seed and SLA sweep.

Those are data and workflow side effects, not DDL. A production start is not schema-inert.

### Destructive SQLite behaviour

`app/db/schema_sync.py` rebuilds SQLite tables by copying and dropping:

- `DROP TABLE timesheet_entries` in `_sqlite_rebuild_timesheet_entries` and `_sqlite_rebuild_timesheet_entries_hours_constraint`.
- `DROP TABLE projects` in `_sqlite_rebuild_projects_for_placeholder_support`.

Those functions are the SQLite compatibility path. They are a reason not to point a business SQLite file at a new build without a backup. PostgreSQL revisions do not use these drops. They also refuse downgrade.

### Remaining risk

The 139 SQLite steps are not represented as Alembic revisions. A PostgreSQL database at `006_operational_evidence` can diverge from what SQLite startup would add. This gate did not diff the two schemas. Closing RR-02 requires that diff, on a disposable PostgreSQL database, and a decision to keep generating one schema from Alembic only. That is a later programme. It was not started here.

### Remediation

1. Do not run Alembic against `protrack.db` or any business database.
2. On a new empty PostgreSQL instance, upgrade to `006_operational_evidence` and compare tables and columns with a fresh SQLite startup.
3. Fold missing PostgreSQL objects into new revisions. Do not replay the 139 steps on PostgreSQL.
4. Keep startup refusal when `alembic_version` is missing or not the head.
5. Decide whether production startup should keep the reminder and SLA sweeps, and document that decision.

## 7. RR-04 — Backup and restore

**Status: PARTIAL.** A SQLite file-copy of synthetic data was demonstrated. A release restore was not.

### What exists

`app/services/backup_service.py`:

- SQLite: `shutil.copy2` of the `DATABASE_URL` file into `Backups/protrack_backup_<timestamp>.db`.
- PostgreSQL: `pg_dump -Fc` into `Backups/protrack_backup_<timestamp>.dump`. The database password is passed through the process environment and is not written by this report.
- SQLite restore copies the current file to `pre_restore_*.db`, then copies the backup over the live file.
- PostgreSQL restore runs `pg_restore --clean --if-exists` against the configured database. The function does not take its own safety copy.
- Filename checks reject `..` and path separators.
- Uploads (`PROTRACK_UPLOAD_DIR`) are not included. Generated documents stored only on disk are not included. There is no retention, encryption, or off-host copy in this code.

`Backups/` is gitignored. No production dump was listed or opened.

### Isolated experiment

The live helper was not used. A temporary SQLite file outside the repository received one synthetic row (`SYN-001`, `100.00`). That file was copied with `shutil.copy2`. The source row was then changed to `999.00`. The backup was copied to a second file. The restored file still had `SYN-001` / `100.00`, and its `synthetic_quote` table definition was present. The mutated source was left at `999.00`, so the restore did not write back onto the source. Byte sizes of the backup and the restored file were both 8192. No upload path was involved. No application database was the source or the destination.

### What this does not prove

- `pg_dump` / `pg_restore` were not run.
- Uploads and import files were not restored.
- The admin API was not called.
- Retention and off-host storage do not exist in code.
- No recovery-time or recovery-point figure is stated, because none was measured.

RR-04 stays open until a non-production PostgreSQL copy is dumped, restored onto a second empty database, and checked for schema plus synthetic rows, and until the upload directory is copied in the same procedure.

## 8. RR-05 — Configuration and secrets

**Status: PARTIAL.** Requirements are documented. The production host is **UNVERIFIED**.

### Checklist (from code and examples, not from a live host)

| Requirement | Evidence | Production status |
|---|---|---|
| `PROTRACK_ENV` outside `development`, `dev`, `local`, `test`, `testing` | `enforces_production_security` | UNVERIFIED on the host |
| `DATABASE_URL` is PostgreSQL and is not the migration or bootstrap role | `security_config_problems` refuses otherwise | UNVERIFIED |
| `PROTRACK_SECRET_KEY` set and not the development default | Startup raises in an enforced environment | UNVERIFIED. The default string is in `config.py` and is not a production secret. |
| `PROTRACK_ENCRYPTION_KEY` set | Same refusal, then `activate_configured_encryption_key` | UNVERIFIED |
| `INTERNAL_RELEASE=false` | Enforced environments refuse `true`. The example files still show `true`, which is correct for development and wrong for production. | UNVERIFIED |
| CORS | `PROTRACK_CORS_ORIGINS`. Example lists the public site. | UNVERIFIED |
| Trusted hosts and HSTS | `PROTRACK_TRUSTED_HOSTS`, `PROTRACK_ENABLE_HSTS` | UNVERIFIED |
| Upload directory on persistent storage | `deploy/README.md`. Health can report degraded if it is not writable. | UNVERIFIED |
| Package install at startup | Disabled when production security is enforced | Verified in code only |
| Alembic head present before start | `assert_postgres_schema_ready` | UNVERIFIED |
| Frontend bundle | `frontend/package.json` version `1.0.0-rc5`. `VITE_API_URL` and `VITE_RELEASE_CANDIDATE` are in the frontend examples. | Build was not repeated in this gate |

### Risks

- Development defaults: `INTERNAL_RELEASE` defaults to true, `DATABASE_URL` in the example is SQLite, token lifetime defaults to 480 minutes, password expiry defaults to 0, session idle timeout defaults to 0. An enforced environment rejects the secret and database defaults. It does not by itself require a shorter token or password expiry.
- `deploy/docker-compose.yml` is a development stack (`PROTRACK_ENV=development`, `INTERNAL_RELEASE=true`). It is not a production configuration.
- `.env` is gitignored. Example files are the tracked configuration. No secret value from an environment file is included here.
- `PROTRACK_AUTO_INSTALL_DEPS` cannot turn package installation back on when production security is enforced.

Do not treat this section as a production configuration review. Nobody inspected the host.

## 9. RR-06 — Test validation

**Status: PARTIAL.** A safe order is defined. Full validation was not executed.

### What is already known

| Run | Result | Database |
|---|---|---|
| Gate 1 full pytest | 1538 passed, 19 failed, 6 skipped | In-memory SQLite, with the later-found lab side effect that Gate 2.1 closed |
| Gate 2.1 failure subset, `PROTRACK_PHASE4=1` | 8 passed, 14 failed, 11 skipped | In-memory SQLite. Lab modules did not connect. |
| Gate 2.2 | 13 passed, 9 failed | Same |
| Gate 2.3 | The nine failures passed. Historical and IT modules: 16 passed. Nearby quote and receivables tests included in a 12-passed run. | Same |
| Frontend `tsc` and `npm run build` | Passed in Gate 1. Not repeated here. | n/a |
| ESLint | 155 errors, 57 warnings in Gate 1. Not changed. | n/a |
| Playwright | Not run. Global setup rewrites the developer admin unless `E2E_SKIP_ADMIN_ENSURE=1`. | Do not run against a business database. |

The original 19 failures are accounted for as 14 SQLite failures plus PostgreSQL tests that were not re-run. All 14 SQLite failures were later fixed or reclassified in Gates 2.2 and 2.3. That statement is about those tests, not about the whole suite on this dirty tree.

### Safety rules for the next run

- `PROTRACK_PHASE4` must not be `migrate-lab`.
- Do not export a PostgreSQL `DATABASE_URL` for the default suite. Tests replace the engine with in-memory SQLite.
- Do not run Playwright until `E2E_SKIP_ADMIN_ENSURE=1` is set and the target is a disposable database.
- Do not run `alembic upgrade` against `protrack.db`.

### Recommended order

**Tier 1, safe on this workstation**

1. `frontend`: `npx tsc -b` and `npm run build`.
2. The Gate 2.3 set: quote PDF, receivables, salary rollup, historical timesheet import, IT data import, public settings, allocation race.
3. `tests/test_phase4_lab_guard.py` with `PROTRACK_PHASE4=1`.

**Tier 2, only with a disposable database**

1. Full `pytest` with `PROTRACK_PHASE4` unset or set to `1`, and with `DATABASE_URL` left as SQLite or unset. Expect a long run (the Gate 1 run was about one hour).
2. PostgreSQL integration (`tests/test_pg_phase4_workflow.py` and RLS tests) only when a person sets `PROTRACK_PHASE4=migrate-lab` on purpose, against loopback `protrack_phase4` or `protrack_test`.
3. A schema diff between that PostgreSQL head and a fresh SQLite startup. That is the RR-02 evidence, not a unit test.

**Tier 3, after a committed candidate and a staging copy**

1. Playwright with `E2E_SKIP_ADMIN_ENSURE=1`.
2. Login, quote, invoice, receivables, and backup list smoke on the staging copy.
3. No production click-through.

### Gaps

ESLint is red. Playwright is unrun. PostgreSQL tests are unrun on this gate. Coverage percentage was not measured. RR-06 cannot close until Tier 1 is repeated on the commit that will be released and Tier 2 has a recorded result.

## 10. RR-11 — Finance sign-off

**Status: OPEN.** The checklist is ready for a finance reviewer. It is not signed.

No live invoice, salary, or customer balance was read. No finance formula was changed in this gate. Rules below are the ones already verified in code and in Gate 2.3 tests.

### Critical scenarios

| Workflow | Implemented | Rule to validate |
|---|---|---|
| Manual quote | Yes. `POST /api/v1/finance/quotes/manual` | Creates a quote and does not create an invoice by itself. |
| Quote PDF extract and confirm | Yes. `POST /quotes/pdf/extract` then `/quotes/pdf/confirm` | Extract does not insert a quote. Confirm inserts one from the reviewed fields. |
| Award / period revenue | Yes, in `_team_rollups` | Gross profit uses calendar-month awards plus retainer, not the open pipeline. |
| Invoice lines | Yes. `POST /quotes/{id}/invoice-lines` | Amount, `line_date`, optional `due_date`, optional `invoice_number`. |
| Partial invoicing and payments | Yes. Invoice and payment line routes. | Outstanding is invoice amount minus allocated payments. A fully paid quote leaves receivables. |
| Receivables aging | Yes. `GET /finance/receivables` | Aged by due date. No due date yields `aging_unavailable`. Buckets are `1_30_overdue`, `31_60_overdue`, `61_90_overdue`, `90_plus_overdue`. |
| Payment terms | Yes. `phase100` and `payment_terms_service.py` | Due date can be calculated from terms. The reviewer should confirm the day count the business uses. |
| Currency | Yes. FX rate routes and quote currency. | A missing locked rate marks receivables totals incomplete. It must not invent a rate. |
| Salary and gross profit | Yes. Employee cost profiles and `_team_rollups` | Salary of a billable member with no primary team still enters operating cost. Net is gross minus operating cost. |
| Historical timesheet import | Yes | A second import with `duplicate_week_action=skip` skips the week unless `ignore_duplicate_check` is true. |
| Customer and project link | Yes | Quote customer match and project tool number. A wrong customer must be correctable before confirm. |

Customer payment lead time, as a named report, was not found as its own endpoint in this pass. Payment timing status on a receivables row is the implemented surface. The reviewer should say if a separate lead-time report is required.

### Sign-off sheet

The reviewer uses synthetic rows only. Status stays blank until that person writes it.

| # | Workflow | Preconditions | Synthetic input | Expected result | Evidence | Reviewer | Status |
|---|---|---|---|---|---|---|---|
| F1 | Quote create | Empty test team and customer | Tool `SYN-Q1`, revenue 1000 INR | Quote exists, invoiced false, no invoice line | API response and quote list | | |
| F2 | PDF extract | Golden text fixture, no live PDF | `QT-2026-27-001`, tool `17974` | No quote row after extract. Fields match. Confirm creates one quote. | Gate 2.3 tests | | |
| F3 | Invoice | F1 quote | Line 1000, due date 45 days ago, number `INV-SYN-1` | Outstanding 1000, bucket `31_60_overdue` | Receivables row | | |
| F4 | Partial payment | F3 | Payment 400 | Outstanding 600, quote still listed | Receivables row | | |
| F5 | Settlement | F3 style quote | Payment equal to the invoice | Quote absent from receivables rows | Receivables list | | |
| F6 | Missing due date | Invoice with `line_date` only | Amount 100 | Bucket `aging_unavailable`. Outstanding still 100. | Receivables row | | |
| F7 | Month gross profit | Team with no award in the current month and one salary | Salary 60000, pipeline ignored | Gross 0. Net lower than gross by at least the salary. | Team rollup | | |
| F8 | Awarded month | Quote awarded inside the calendar month | Known award amount | Gross uses that award, not a second copy of the pipeline. | Team rollup | | |
| F9 | Foreign currency | No rate loaded | Quote in USD | Totals marked incomplete. No guessed INR amount. | Receivables `totals_status` | | |
| F10 | Duplicate timesheet | One imported week | Same file, action `skip` | `rows_skipped` 1, `rows_imported` 0 | Import job summary | | |

Sign-off is a named person, a date, and a note that F1–F10 were run on a synthetic database. This document does not contain that signature.

### Finance risks still open

- Live balances were not compared. They must not be compared on production during a later gate without a named finance owner and a read-only copy.
- Payment-terms day counts are implemented and not signed.
- Folder and master historical imports can still ignore duplicate checks. The single-file path used by the UI does not.
- FX incomplete totals need the reviewer to accept the “incomplete” behaviour.

## 11. Cross-blocker dependencies

| ID | Original issue | Evidence now | Status | Remaining risk | Required action | Depends on | Next gate |
|---|---|---|---|---|---|---|---|
| RR-01 | Dirty tree, no release hash | HEAD `c7aafad`, 14 ahead, scope classified in section 5 | PARTIAL | Two people can still disagree on which dirty files belong | Owner accepts the file list and commits it | None | Baseline commit. Not Gate 3. |
| RR-02 | SQLite sync versus Alembic | 114 modules, 139 steps, PostgreSQL head check, documented drops | OPEN | Schemas can diverge. Startup continues after a SQLite step failure. | Disposable PostgreSQL diff. New revisions only for real gaps. | RR-01 commit, so the diff is of the release tree | After the baseline commit |
| RR-03 | Docs versus PostgreSQL guard | `deploy/README.md` greenfield steps corrected in this gate. Host engine still unknown. | PARTIAL | Someone could still deploy the compose file as production | Confirm the host engine without this gate connecting to it | An operations owner | With RR-05 |
| RR-04 | No proved restore | Synthetic SQLite copy proved. Uploads and PostgreSQL not proved. | PARTIAL | A bad PostgreSQL deploy has no rehearsed way back | Dump and restore a disposable PostgreSQL database, plus the upload directory | RR-02 database | Still Gate 3’s job, after RR-01 |
| RR-05 | Host config unknown | Checklist in section 8. Host not opened. | PARTIAL | Defaults are safe only when `PROTRACK_ENV` is enforced | Owner fills the checklist on the host and stores secrets outside git | No production access from this agent | With the operations owner |
| RR-06 | Suite not green on this tree | Gate 2.3 scoped tests passed. Full suite not repeated. | PARTIAL | A dirty-tree regression outside the nine tests | Tier 1, then Tier 2, on the committed hash | RR-01 | After the commit |
| RR-11 | Finance unsigned | Checklist F1–F10 written. No signature. | OPEN | A rule the business does not accept could still ship | Finance reviewer completes section 10 on synthetic data | RR-06 Tier 1 finance tests | Before Gate 3 approval |

## 12. Evidence collected

- `git status -sb`, `git rev-parse`, `git log origin/rca/shared-regression-recovery..HEAD`, ahead/behind count `0 14`.
- `app/main.py` lifespan, `app/db/schema_guard.py`, six Alembic revisions, `app/services/backup_service.py`, `app/core/config.py`, `.env.example`, `frontend/.env.example`, `deploy/README.md`.
- Startup step count 139, from the `startup_steps` list.
- Schema-sync file count 114.
- `DROP TABLE` locations in `app/db/schema_sync.py` only, three statements.
- Temporary SQLite copy: restored row `('SYN-001', '100.00')`, source left at `999.00`.
- Prior test counts from Gates 1, 2.1, 2.2, and 2.3. No new full suite.

## 13. Risks remaining

- The release hash does not exist yet.
- SQLite and PostgreSQL schemas are not proven identical.
- PostgreSQL startup still writes seeds, reminders, and SLA state.
- SQLite startup can rebuild `projects` and `timesheet_entries`.
- Backup omits uploads. PostgreSQL restore has no safety copy inside the function.
- Production configuration was not seen.
- ESLint is red. Playwright and the full suite were not run on this tree.
- Finance has a checklist and no signature.

## 14. Recommended next gate

Do not start Gate 3.

The next gate is a baseline decision: the owner marks each dirty path as in or out using section 5, then commits only the accepted paths. After that hash exists, a later gate can create an empty PostgreSQL database, upgrade it to `006_operational_evidence`, diff it with SQLite, and rehearse backup and restore there. Gate 3 stays closed until that hash and that rehearsal exist.

## 15. No production access

This gate did not connect to a production host, a production database, or a production file share. It did not read customer, invoice, salary, or payment records.

## 16. No deployment

No service was started against a production configuration. Docker compose was not applied. No package was published.

## 17. No commit, push, merge, or tag

No `git commit`, `git push`, merge, or tag was run. The working tree was not cleaned. The only application-adjacent edit was the greenfield PostgreSQL paragraph in `deploy/README.md`, so the written install steps match `schema_guard.py`.
