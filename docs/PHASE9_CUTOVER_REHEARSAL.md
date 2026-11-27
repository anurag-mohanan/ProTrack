# Phase 9 cutover rehearsal

This was a rehearsal. The live application was not switched to PostgreSQL. The original SQLite file was not opened for writing by this rehearsal. No production cutover was performed.

Recommendation: **NO-GO.**

## Source snapshot

The operational file is `C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db`.

At snapshot time it was 7,344,128 bytes, last modified `2026-11-27T12:32:25Z`, SHA-256 `292aa98134712f53feedda8b9c7b76b2313de26d269d46c93d59943c1ba931ad`. The copy was made with SQLite's backup API from a `mode=ro` connection. The hash was the same immediately after the copy.

Snapshot: `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase9-snapshot.db`

- SHA-256 `b7c1eacd930a5f16cba42ec61321082969c1390d167833df6534b4dccc84c890`
- Size 7,344,128 bytes
- `PRAGMA integrity_check` = ok
- Foreign-key violations = 0
- 198 tables, 1,039 rows

After the rest of the rehearsal, the live file's hash was `0e427be59757fc5b61364d226ac8dcd73148369c094db865297bf5f64f02e60e` and its size was 7,364,608 bytes. This rehearsal did not write that file. The loaded database matches the snapshot, not the file as it existed at the end of the phase. A real cutover would need a new snapshot taken while writes are stopped. This snapshot is already stale relative to the live file.

### What the snapshot contains

| Table | Rows |
|---|---:|
| users | 14 |
| customers | 9 |
| contacts | 5 |
| projects | 24 |
| milestones | 168 |
| timesheets | 4 |
| timesheet_entries | 2 |
| training_courses | 5 |
| quotes | 0 |
| quote_invoice_lines | 0 |
| quote_payment_lines | 0 |
| expenses | 0 |
| tickets | 0 |
| document_assets | 0 |
| assets | 0 |

One tenant: `00000000-0000-4000-8000-000000000001`. Quotes, invoices, payments, expenses, tickets, and document rows are absent. They were not invented.

## Migration

Target: host `127.0.0.1`, port `54329`, database `protrack_phase9`, owner `protrack_migrator`. It did not exist before this phase. It was not `protrack_rehearsal`, `protrack_empty`, or `protrack_phase4`.

Schema was applied with Alembic as `protrack_migrator` through `003_tenant_bind`. A fresh database could not create policies because revision 001 now calls `protrack_active_tenant()` before revision 003 creates it. Revision 001 installs a function that returns null, and revision 003 replaces it with the bind-table lookup. Existing databases were not rebuilt.

Load used the read-only snapshot and `protrack_migrator`. Duration about 6.1 seconds. Result: 1,039 source rows, 1,039 migrated, 0 failed. Report: `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase9-report.json`.

## Reconciliation

Overall PASS. Every compared table has the same row count. No missing rows, no extra rows, no primary-key count gap.

Eleven tables are WARNING because a SQLite VARCHAR or declared BLOB column maps to a PostgreSQL enum or uuid type. Counts still match. This is the same type-review class as the earlier rehearsal, not a dropped row.

Financial tables match because both sides have zero quote, invoice, payment, and expense rows. There are no amounts, taxes, or partial payments to reconcile. That is not evidence that Prosohm finance totals survived a migration.

## Application reads

Connected as `protrack_app` on `protrack_phase9` (not superuser, not `BYPASSRLS`).

- No bind: 0 projects.
- `set_config('app.current_tenant_id', ...)`: still 0 projects.
- Direct insert into `tenant_runtime_bind`: denied.
- `protrack_bind_tenant` of the real tenant: 24 projects, 9 customers, 5 contacts, 168 milestones, 4 timesheets, 2 entries, 5 courses, 0 quotes, 0 expenses, 0 tickets, 0 documents.
- `protrack_bind_tenant` of an unknown tenant: rejected.

A synthetic user `phase9-rehearsal@example.com` was created in the rehearsal database only, used for HTTP, and then deleted. Users returned to 14, matching the source. Login succeeded. A wrong password returned 401. HTTP counts: projects 24, customers 9, timesheets 4, quotes 0, expenses 0, tickets 0.

## Tenant security

`protrack_app` can still choose the real tenant by calling `protrack_bind_tenant`. This rehearsal used that function. `set_config` alone does not. Bind-then-read still reveals the tenant after a user id is bound. These remain cutover blockers. The rehearsal was allowed to continue because the database is isolated. The recommendation stays NO-GO.

## Loader databases

Unchanged, still without Alembic, still not application databases:

| Database | Host:port | Tables | Role used to inspect | Lifecycle |
|---|---|---:|---|---|
| protrack_loader_fk4 | 127.0.0.1:54329 | 4 | protrack_migrator | disposable loader fixture, do not stamp |
| protrack_loader_synth | 127.0.0.1:54329 | 2 | protrack_migrator | disposable loader fixture, do not stamp |
| protrack_loader_uuid | 127.0.0.1:54329 | 2 | protrack_migrator | disposable loader fixture, do not stamp |
| protrack_loader_uuid2 | 127.0.0.1:54329 | 2 | protrack_migrator | disposable loader fixture, do not stamp |

They are created by loader tests, initialized by those tests, not migrated by Alembic, and not safe to stamp. Cleanup is "do not drop unless a later change explicitly retires that test." They were not modified.

## Files

`uploads` has 207 files, about 9.7 MB: `documents` 25, `it_data_import` 92, `it_migration` 87, `company` 2, plus one preview spreadsheet. `document_assets` has 0 rows in the snapshot, so those 25 document files have no tenant owner in the database. They were not copied and not assigned to a tenant. New uploads still go under `tenants/<tenant id>/`. Production files were not moved.

## Backup and restore

`pg_dump -Fc` of `protrack_phase9` as `protrack_migrator`.

- File: `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase9.dump`
- Size: 1,127,347 bytes
- SHA-256: `dcfc010af07b0d669d4247ada0bfc0eef1a9683b8b7e4b2fc802f40ad129c9ce`
- Dump time: 0.3 seconds

Restored into a new database `protrack_phase9_restore` on the same host and port. Restore time: 1.7 seconds. The restore database was empty before the restore. It was not the source rehearsal database and not SQLite.

Counts matched on both databases: projects 24, customers 9, milestones 168, timesheets 4, quotes 0, tickets 0, users 14.

On this small lab copy, RPO is the moment of the dump and RTO was under two seconds. That measurement is not a production recovery target.

Neither rehearsal database was dropped.

## Cutover simulation

What was simulated, in order: identify the SQLite file, backup-API snapshot, integrity check, new PostgreSQL database, Alembic, load, reconcile, read as `protrack_app`, HTTP login against migrated rows, dump, restore, compare counts. The live application was not frozen and was not repointed. Writes continued on the live SQLite file after the snapshot, which is why a real cutover needs a write freeze before the final copy.

Rollback for this rehearsal is: leave the live application on SQLite, keep the snapshot, and ignore `protrack_phase9` and `protrack_phase9_restore`. Alembic downgrade was not used. The original snapshot file was not deleted.

## Regression and performance

PostgreSQL checks for this rehearsal are the load, the reconciliation, the `protrack_app` reads, and the HTTP reads above. The full SQLite suite was not re-run. Frontend build was not run. Load was about 6 seconds. Snapshot was about 2 seconds. Dump 0.3 seconds. Restore 1.7 seconds. No production-sized performance claim is made.

## Readiness

| Category | Status |
|---|---|
| Source SQLite identification | PASS |
| Snapshot integrity | PASS WITH CONDITIONS |
| Migration execution | PASS |
| Table reconciliation | PASS |
| UUID reconciliation | PASS WITH CONDITIONS |
| Enum reconciliation | PASS WITH CONDITIONS |
| Foreign key reconciliation | PASS |
| Financial reconciliation | NOT TESTED |
| Tenant-context security | FAIL |
| Identity lookup security | FAIL |
| RLS | PASS WITH CONDITIONS |
| Database role architecture | PASS WITH CONDITIONS |
| Alembic lifecycle | PASS WITH CONDITIONS |
| Customers | PASS |
| Projects | PASS |
| Timesheets | PASS |
| Quotes | NOT TESTED |
| Invoices | NOT TESTED |
| Payments | NOT TESTED |
| Expenses | NOT TESTED |
| Tickets | NOT TESTED |
| IT | NOT TESTED |
| HR | PASS WITH CONDITIONS |
| File migration rehearsal | FAIL |
| File isolation | PASS WITH CONDITIONS |
| Backup | PASS |
| Restore | PASS |
| Regression testing | PASS WITH CONDITIONS |
| Performance assessment | PASS WITH CONDITIONS |
| Deployment plan | PASS WITH CONDITIONS |
| Rollback rehearsal | PASS WITH CONDITIONS |

Snapshot condition: the live file changed after the copy. UUID and enum conditions: 11 type-review warnings with equal counts. RLS condition: policies work for a missing bind and ignore `set_config`, but `protrack_bind_tenant` still selects a tenant. HR condition: 5 training courses were read in SQL; the HTTP course route used in the check returned 404. IT assets in the snapshot: 0.

## NO-GO

Do not cut over.

Blockers:

1. `protrack_app` can call `protrack_bind_tenant` and read that tenant. Severity: critical. Required action: a bind the application role cannot forge. Verification: this rehearsal called the function and saw 24 projects.
2. Bind-then-read still reveals a user's tenant. Severity: high. Same remediation as item 1.
3. The live SQLite file changed after the snapshot. Severity: high for cutover timing. Required action: a write freeze, a new snapshot, and a new reconciliation immediately before any cutover.
4. The source has no quotes, invoices, payments, expenses, or tickets. Severity: high for those modules. Required action: do not claim those workflows were proved on Prosohm data. If the business expects those records, find where they actually live before cutover. Do not fabricate them.
5. 25 document files and 179 other upload files are not tied to `document_assets` rows and were not separated by tenant. Severity: high. Required action: an inventory that can prove tenant ownership, then a copy. Do not guess ownership.
6. Signup, billing, and SaaS onboarding are still out of scope and are not built.

Phase 10, an approved production cutover, needs a separate written approval, a fresh snapshot, and a named decision. This document is not that approval.
