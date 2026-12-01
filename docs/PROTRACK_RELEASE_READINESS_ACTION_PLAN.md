# ProTrack release readiness action plan

Date: 1 December 2026. Gates 2, 2.1, and 2.2 finished **PARTIAL**. Gates 2.3, 2.4, 2.5, and 2.6 finished **PASS** as investigation or review only. None of these gates authorizes Gate 3 or a deployment. Gate 2.6 did not stage or commit.

Before Gate 3, the test helper must stay fail-closed: do not set `PROTRACK_PHASE4=migrate-lab` unless a person intends to migrate the local lab. The ordinary suite must be run with that variable unset or set to any other value.

Dependency for every later gate: `docs/PROTRACK_RELEASE_READINESS_AUDIT.md` findings RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 stay open. RR-03 is documented in code terms, and the live database engine is still unconfirmed.

## Gate 2 — Release preparation and remediation

Status: **PARTIAL**, completed as preparation only. The report is `docs/PROTRACK_GATE_2_RELEASE_PREPARATION_REPORT.md`.

Purpose: make one identifiable revision and close the items that block a rehearsal.

### Mandatory

1. Decide the production database: keep SQLite only if the production-security guard is explicitly changed and approved, or move the documented host to PostgreSQL. Do not leave `deploy/README.md` and `security_config_problems()` in conflict.
2. Write the schema steps for that choice. Include the startup schema-sync behaviour and the Alembic revisions. Do not run them on production in this gate.
3. Select the git revision to release. Commit or discard the usability work only when the repository owner asks. Do not deploy the dirty tree.
4. Record the version string that the frontend bundle and the API will show. Align the RC4 example with RC5 or set the real release label.
5. List required environment variable names. Do not commit values.
6. Keep optional UI restyles, new features, and unrelated refactors out of this release.

### Recommended, not required to start Gate 3

- Full pytest run on the isolated database.
- Playwright with `E2E_SKIP_ADMIN_ENSURE=1` so the developer admin account is not rewritten.
- A written decision on token lifetime and impersonation.

### Acceptance

- One commit hash is named. Not met. HEAD remains `c7aafad77d924d17b07ed03570ace05ca7f404cd`, and the release changes are still uncommitted. A commit needs a separate approval.
- Database target is one sentence that matches the code. Met in documentation: development and test may use SQLite; production and staging require PostgreSQL at Alembic head `006_operational_evidence`.
- Schema and rollback steps are written. Met as a procedure. Not rehearsed.
- No production change has been made. Met.

### Approval

A named owner accepts a committed revision and the database target before Gate 3. Do not start Gate 3 against the dirty tree.

## Gate 2.3 — Remaining regression resolution

Status: **PASS** for the nine failures. The report is `docs/PROTRACK_GATE_2_3_REGRESSION_RESOLUTION_REPORT.md`.

The nine tests pass on in-memory SQLite. Two application fixes were required: single-file historical import checks duplicate weeks by default, and IT import keeps the source asset number when a model has no make. The other seven failures were stale tests. RR-01, RR-02, RR-04, RR-05, RR-06, and RR-11 stay open. Do not start Gate 3.

## Gate 2.4 — Release blocker closure assessment

Status: **PASS** as an assessment only. The report is `docs/PROTRACK_GATE_2_4_RELEASE_BLOCKER_CLOSURE_ASSESSMENT.md`.

RR-01 is PARTIAL, RR-02 is OPEN, RR-04 is PARTIAL, RR-05 is PARTIAL, RR-06 is PARTIAL, and RR-11 is OPEN. None is closed. The next action is an owner decision on the dirty-tree scope and a commit of that scope. Gate 3 still waits for that hash plus a backup and restore on a non-production PostgreSQL copy.

## Gate 2.5 — Release scope review

Status: **PASS** as an owner-review packet only. The report is `docs/PROTRACK_GATE_2_5_RELEASE_SCOPE_REVIEW.md`. No commit was created by that gate. The owner still has to mark each group include, exclude, defer, or review.

## Gate 2.6 — Approved scope verification

Status: **PASS** as a verification packet only. The report is `docs/PROSOHM_GATE_2_6_SCOPE_VERIFICATION.md`. Nothing was staged or committed by this gate. HEAD is now `2ec0c5d` because a separate commit landed while the inventory was open. That commit was not created here and was not amended.

## Gate 3 — Deployment plan and backup verification

Do not start until an owner accepts a committed revision. Gate 2 did not verify backup or restore.

Purpose: prove backup, restore, migration, and rollback on a copy.

The current tools, unread and unexecuted in Gate 2:

- `create_database_backup` copies the SQLite file, or runs `pg_dump -Fc` for PostgreSQL, into `Backups/`. It does not copy `PROTRACK_UPLOAD_DIR`.
- `restore_database_backup` copies a named `.db` back, or runs `pg_restore --clean --if-exists` for a `.dump`. SQLite restore first copies the current file to `pre_restore_*.db`. PostgreSQL restore has no safety copy inside the function.
- Both endpoints require an Admin role. Do not call them on production during Gate 3.
- Retention, encryption, and off-host storage are not implemented in this code. A Gate 3 copy needs a location outside the application directory and a checksum.
- Rollback remains the previous build plus that copy. Do not use `alembic downgrade`. Current revisions refuse it.
- Include the upload directory in the same copy. The database backup does not.

Steps:

1. Copy the database and the upload directory. Do not freeze or read production until the owner authorizes that copy.
2. Run the chosen schema steps on the copy only.
3. Restore the backup onto a second copy and compare row counts for projects, customers, users, timesheets, quotes, and invoices.
4. Start the release build against the restored copy. Confirm `/health` and a login.
5. Write the rollback: previous build plus the backup. Do not plan on `alembic downgrade`.
6. Name who may execute Gate 5 and who may call a rollback.

### Acceptance

- Backup file exists and was restored.
- Schema rehearsal completed on the copy.
- Rollback steps are specific to this revision.
- Production is still unchanged.

### Approval

The owner signs the rehearsal record before any pre-production test that uses a fresh production copy.

## Gate 4 — Pre-production validation

Purpose: run the release suite against the rehearsed copy, not against production.

Environment: the restored copy from Gate 3, with production-like settings (`INTERNAL_RELEASE` false, real secrets present only in that environment, application database role if PostgreSQL).

Required checks:

- Frontend `npm run build`.
- Backend suite agreed in Gate 2, including finance currency, customer lifecycle, project lifecycle, access control, HR, sales, and report authorization.
- PostgreSQL and RLS tests if the target is PostgreSQL.
- Login, project list, planning board, one timesheet read, one finance total, one HR page, one sales page, and one admin page that does not mutate data.
- A non-admin role if an existing account is provided. Do not create a user and do not guess passwords.
- Confirm imports, backups, and user deletion are not clicked.

### Acceptance

- Build succeeds.
- Agreed tests pass, or each failure is classified as a product defect or a test defect without weakening the assertion.
- No write was made to production.

### Approval

The owner accepts the validation record before Gate 5.

## Gate 5 — Production deployment

Do not start until Gates 2–4 are accepted in writing.

Proposed sequence:

1. Maintenance window and a fresh backup, including uploads.
2. Confirm the backup can be listed and is non-empty before the application stops.
3. Stop the application. Do not stop it before the backup check.
4. Deploy the named revision only.
5. Apply the rehearsed schema steps.
6. Start the application with the approved environment.
7. Checkpoint: `/health`, one admin login, and one read-only page. If any of those fail, roll back before users return.
8. Rollback decision point: any failed migration, failed health check, failed login, or finance total that does not match the pre-deploy check. Rollback is the previous build plus the Gate 5 backup.

### Approval

The deployment owner and a second person both confirm the revision hash at the start of the window.

## Gate 6 — Production validation and monitoring

First hour, read-only where possible:

- Login and sign-out.
- Projects list and planning board load.
- Workforce page allowed for that user.
- Timesheet list loads. Do not submit a correcting entry unless the business owner asks.
- One finance total matches the pre-deploy note.
- One report opens.
- HR and sales pages open for an authorized user.
- No new error spike in the application log.

Watch for one business day: login failures, 500 responses, backup job success, and upload writes. The observer is the person named in Gate 3.

### Acceptance

Critical reads succeed and the finance check matches. Any mismatch returns to the Gate 5 rollback decision.

## Gate 7 — Release closure

Record:

- Revision hash and version label.
- Time of deploy and time of the observation window.
- Backup identifier and restore rehearsal identifier.
- Tests and pages that were run.
- Accepted risks RR-07 and RR-08 if they remain.
- Names of the deployer and the approver.

The release is closed only when that record exists. Absence of an incident during the hour is not a substitute for the backup and schema evidence.

## What this plan does not include

No further usability stage. No new module. No production connection during Gate 1. No automatic start of Gate 2.
