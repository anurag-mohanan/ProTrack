# Phase 10 — Cutover blocker closure

Phase 10 did not cut over. The live application still uses SQLite. The original database was opened read-only. No production database was dropped, overwritten, or frozen.

**Recommendation: NO-GO.** Phase 10 is incomplete as a production-readiness gate. The specific `protrack_bind_tenant(uuid)` attack from the Phase 9 rehearsal is closed. A shared application role that knows a user id or a job id can still enter that identity's tenant. Finance and ticket tables in the authoritative source are empty, so those workflows are not proved from Prosohm rows. Existing uploads are not tied to document rows.

This is not approval to start a production migration.

## 1. Executive summary

The application role can no longer call `protrack_bind_tenant`. On the new isolated database, that call is permission-denied, an unbound session sees 0 projects, and binding an existing user sees the migrated 24 projects. `set_config('app.current_tenant_id', ...)` still selects nothing.

The same session can then read `users.tenant_id`. Identity lookup still returns a user id for an email. Those two facts together are the remaining tenant-selection and disclosure path. It is acceptable only for the current single-company process, where the database credential is a server secret and there is one tenant. It is a blocker for a second tenant. Signup, billing, and SaaS onboarding were not built.

The live SQLite file grew after the Phase 9 snapshot because the application was still running and the file is in rollback-journal mode, not WAL. Row counts stayed 1039. Three tables changed. A new consistent snapshot was taken and loaded into `protrack_phase10`. Load and reconciliation passed. Quotes, invoices, payments, expenses, and tickets are zero in the source, the snapshot, and the rehearsal.

## 2. Tenant binding

### Architecture

Documented before the change, and implemented in Alembic `004_restrict_bind`:

- Row-level security still compares `tenant_id` to `protrack_active_tenant()`, which reads `tenant_runtime_bind` for the current backend. The application role cannot insert that row.
- `protrack_bind_tenant(uuid)` remains owned by `protrack_migrator` so the security-definer helpers can call it. `EXECUTE` is revoked from `protrack_app`.
- `protrack_bind_user(uuid)` binds the tenant of one active user and returns void.
- `protrack_bind_job(uuid)` binds the tenant of one job and returns void.
- `protrack_next_queued_job_id()` returns the oldest queued job id. The worker does not pass a tenant id.
- Application code never sends a tenant UUID into PostgreSQL. A user id or a job id is required. Anything else clears the bind.

### Threat model

| Threat | What holds | What does not |
|---|---|---|
| Accidental missing context, pooled connection, raw SQL, relationship load | An empty bind matches no rows. `set_config` does not select a tenant. Policies are forced. | A bug that sets a real user id or job id still enters that identity's tenant. |
| Deliberate `protrack_bind_tenant(tenant uuid)` | Closed for `protrack_app`. Proved on `protrack_phase10`: execute privilege is false and the call is denied. | Closed only for that function. |
| Deliberate `protrack_bind_user` or `protrack_bind_job` | The caller must know an existing user id or job id. An unknown id is rejected. | Not closed. The application role is still the trust boundary. |

The Phase 9 rehearsal used `protrack_bind_tenant` and saw 24 projects. That call now fails. Binding a real user still sees those 24 projects, which is the legitimate path.

### Verification

Runtime role `protrack_app` (not superuser, not `BYPASSRLS`):

- Unbound `projects` count: 0.
- After `protrack_bind_user` of one migrated user: 24 projects, 9 customers, 0 quotes, 0 expenses, 0 tickets.
- Direct `protrack_bind_tenant`: permission denied.
- Matrix, coverage, runtime, and tenant-context tests passed on the lab databases after the migration.

`protrack_phase4` contains extra membership users created so the matrix can bind through `protrack_bind_user`. They are test fixtures, not Prosohm business data.

## 3. Identity disclosure

Lookup functions still return only `id`. They are `SECURITY DEFINER`, `search_path=public`, and granted to `protrack_app`. `protrack_bind_user` no longer returns a tenant id.

A SQL caller who knows an email can look up the user id, call `protrack_bind_user`, and then read `users.tenant_id` and the rest of that tenant. Login HTTP responses stay generic. This test confirmed the disclosure path on purpose and does not treat it as fixed.

Invalid and missing logins were exercised by the startup test against `protrack_empty` (`401` for an unknown account). That test also confirmed startup does not change the Alembic revision.

## 4. Source SQLite investigation

Authoritative operational file:

| Item | Value |
|---|---|
| Path | `C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db` |
| Environment | The running SQLite application. Not PostgreSQL. |
| At the Phase 10 snapshot | 7,417,856 bytes, SHA-256 `10234a749deecbc6f63ac474a2e0b36237360ba123f24697ad1b5337a29a3162` |
| Journal | `delete`. No `-wal` or `-shm` file. |
| Other `.db` files in the project directory | None. |
| Integrity | `ok`. Foreign-key check violations: 0. |
| Tables / rows | 198 / 1,039. One tenant. |

The Phase 9 snapshot is still the earlier file `protrack-phase9-snapshot.db` (7,344,128 bytes). It was not overwritten. Compared with the live file before the new snapshot:

- Page count 1,793 to 1,811. Freelist 260 to 267. Schema cookie 1 to 1,332.
- Row counts: no table changed. Totals remained 1,039.
- Content hashes differed for `org_departments`, `team_commercial_terms`, and `teams`.
- The differences are `updated_at` on all three, `notes` on one commercial-terms row, and `description` on one team row. Lengths of the timestamp values did not change. One notes value and one description value changed length. The values were not printed.

The Phase 9 rehearsal opened the live file with `mode=ro` and `query_only`. It did not write it. The file uses rollback-journal mode, so a committed write from the running application updates the main file immediately. Startup on SQLite still runs `create_all` and the phase schema sync, which explains the schema-cookie jump. The Phase 9 snapshot was a consistent copy of the file at that time. The live file moved on because the application was not frozen.

## 5. Snapshot process

`scripts/phase10_snapshot.py` opens the source with `mode=ro` and `query_only`, copies it with the SQLite backup API, and refuses to overwrite an existing snapshot. A filesystem copy is not the method.

| Check | Result |
|---|---|
| Snapshot | `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase10-snapshot.db` |
| Taken | 2026-11-27T14:50:13Z |
| Source unchanged during the backup | Yes. Same size, mtime, and SHA-256 before and after. |
| Snapshot size | 7,417,856 bytes |
| Snapshot SHA-256 | `608e02be5f2b4d35fc38d9d8e9e8fb0632a66ad5dca6250954dea0fc50b8834a` |
| Integrity / foreign keys | `ok` / 0 |
| Rows | 1,039 |

The snapshot hash differs from the source hash because the backup API writes a new file image. Integrity and the row inventory match. The snapshot is the migration input. The live file remains the operational file and can change again after this timestamp.

`scripts/sqlite_source_inventory.py` refuses the live `protrack.db` and prints table names, row counts, and whether `tenant_id` exists. It does not print cell values.

## 6. Finance data

There is no separate invoices or payments table. Invoices are `quote_invoice_lines`. Payments are `quote_payment_lines`.

| Table | Source | Snapshot | Rehearsal | Status |
|---|---:|---:|---:|---|
| quotes | 0 | 0 | 0 | PASS as an empty source. Not a business proof. |
| quote_invoice_lines | 0 | 0 | 0 | Same. |
| quote_payment_lines | 0 | 0 | 0 | Same. |
| quote_payment_milestones | 0 | 0 | 0 | Same. |
| expenses | 0 | 0 | 0 | Same. |
| company_finance_settings | 1 | 1 | 1 | Settings, not a transaction. |
| customers | 9 | 9 | 9 | PASS |
| projects | 24 | 24 | 24 | PASS |

No second SQLite file in the project directory holds these rows. The loader does not drop these tables. They were empty in the Phase 9 snapshot and they are empty now. Migrated finance workflows cannot be proved from Prosohm rows. Synthetic finance tests from earlier phases are not evidence of this data.

## 7. Ticket data

| Table | Source | Snapshot | Rehearsal | Status |
|---|---:|---:|---:|---|
| tickets | 0 | 0 | 0 | PASS as an empty source. Not a business proof. |
| ticket_comments | 0 | 0 | 0 | Same. |
| ticket_sla_policies | 4 | 4 | 4 | Policy templates, not tickets. |

No ticket assignments table with rows was found in the inventory. Ticket workflows are not proved from Prosohm rows.

## 8. Migration exclusions

The loader copies every shared table. It does not filter out finance or tickets. A table is `NOT MIGRATED` only when it has no shared columns or exists only in SQLite. This load had no such table with rows, and zero failed rows.

Rows are skipped only when the target already has the same count, or when `ON CONFLICT DO NOTHING` finds an existing primary key. That is idempotence, not an exclusion of business data.

Eleven reconciliation warnings are type-review items, with equal counts: `activities`, `contacts`, `customers`, `milestones`, `notifications`, `project_template_milestones`, `project_templates`, `projects`, `timesheet_entries`, `timesheets`, `users`. Declared SQLite affinity and the PostgreSQL column type differ. Amount checks did not fail. Tenant mismatches: 0. Foreign-key orphans: 0. Cross-tenant relationships: 0.

## 9. Document ownership

No new document table was added. `document_assets` already stores the tenant, storage key, filename, content type, size, checksum, uploader, and owning entity. New files are stored under `uploads/documents/tenants/<tenant id>/...`. The storage key is not the authorization check. Download resolves the row first, then rejects `..`, absolute keys, and a key under another tenant's directory.

Client-supplied tenant ids do not choose the directory. `require_tenant_id()` does, and an uploader from another tenant is rejected.

## 10. Existing files

The upload tree was counted, not moved, copied, or deleted. File names are not listed here.

| Location | Files | Database rows | Classification |
|---|---:|---:|---|
| uploads/documents | 26 | `document_assets` = 0 | Unverified. Missing metadata and missing a reliable tenant. Not assigned. |
| uploads/company | 2 | Not document rows | Unverified. Left in place. |
| uploads/it_data_import | 92 | Not document rows | Unverified import artifacts. |
| uploads/it_migration | 87 | Not document rows | Unverified import artifacts. |
| report preview workbook | 1 | None | Unverified. |

Phase 9 saw 25 files under `documents`. There are 26 now. Nothing in this phase attached them to a tenant. Remediation is a later, explicit review of each file against a business record. Guessing a tenant, or deleting a file, is not that review.

## 11. File isolation

`tests/test_document_tenant_paths.py` passed. It writes synthetic bytes in a temporary directory and checks:

- a new key stays under that tenant
- `..` in a filename is stripped
- a path that escapes the documents root is rejected
- a key under another tenant's directory does not resolve for the first tenant

This is application path enforcement with synthetic files. It is not a browser upload against production files, and it is not proof that the 26 existing files are owned.

## 12. Migration baseline

| Item | Value |
|---|---|
| Input | Phase 10 snapshot above |
| Database | `protrack_phase10` on `127.0.0.1:54329` |
| Role used to load | `protrack_migrator` |
| Alembic | `004_restrict_bind` |
| Live SQLite | Not the load source. Not modified. |
| Previous lab databases | Left in place, including `protrack_phase9` and `protrack_phase9_restore` at revision `003_tenant_bind` |

`protrack_empty`, `protrack_auth_synth`, `protrack_phase4`, and `protrack_rehearsal` were upgraded to `004_restrict_bind`. Loader databases were not stamped.

## 13. Migration rehearsal

Load of the snapshot into `protrack_phase10`: PASS. 1,039 source rows, 1,039 migrated, 0 failed. This is not a cutover. The API was not pointed at this database.

## 14. Reconciliation

Reconcile overall: PASS. Source records equal target records. The eleven warnings are the type-review list in section 8. No tenant mismatch, no foreign-key orphan, and no cross-tenant relationship was reported.

## 15. Authenticated workflows

Using `protrack_app` on `protrack_phase10`:

| Workflow | Result | Evidence class |
|---|---|---|
| Unbound read | 0 projects | Security |
| Bind existing user, projects | 24 | Migrated |
| Customers | 9 | Migrated |
| Timesheets | 4 in the source inventory | Migrated counts. Not clicked through the UI. |
| Quotes, invoices, payments, expenses | 0 | Untested. Source is empty. |
| Tickets | 0 | Untested. Source is empty. |
| Documents | 0 rows | Untested against real files. |
| Invalid login | 401 on `protrack_empty` | Synthetic unknown account |
| Real user password login | Not run | Production passwords were not used |

IT, HR, and reports were not clicked through as a signed-in Prosohm user.

## 16. Backup and restore

| Item | Value |
|---|---|
| Source database | `protrack_phase10` |
| Method | `pg_dump -Fc` as `protrack_migrator`, then `pg_restore` |
| Dump | `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase10.dump` |
| Size / SHA-256 | 1,128,084 bytes / `4cae9f8f8702f18b4da2874be999d5019bb95afc0822764613c8346e8f547ce3` |
| Dump duration | 0.4 seconds |
| Restore database | `protrack_phase10_restore` (created only because it did not exist) |
| Restore duration | 1.6 seconds |
| Counts | Match on projects, customers, milestones, timesheets, quotes, tickets, expenses, users, document_assets |

RPO for this exercise is the Phase 10 snapshot timestamp, not a continuous archive. RTO in this lab, for this database, was under two seconds. That number is not a production RTO. The restore was not done into a production instance. Restore did not re-run the business UI.

## 17. Regression

Passed after the migration:

- `tests/test_pg_tenant_context.py`
- `tests/test_pg_rls_coverage.py`
- `tests/test_pg_rls_matrix.py`
- `tests/test_pg_rls_runtime.py` (including startup and the background-job test)
- `tests/test_pg_rls.py`
- `tests/test_postgres_foundation.py`
- `tests/test_document_tenant_paths.py`

The full pytest suite and the frontend build were not run. Assertions were not weakened to obtain these results. The matrix now binds with `protrack_bind_user` because `protrack_bind_tenant` is no longer granted.

## 18. Cutover blocker matrix

| Blocker | Previous | Current | Evidence | Impact |
|---|---|---|---|---|
| Arbitrary tenant binding | Open | PARTIAL | `protrack_bind_tenant` revoked and denied. `protrack_bind_user` / `protrack_bind_job` remain. | Critical for a second tenant. Accepted only as a single-company residual. |
| Tenant identity disclosure | Open | PARTIAL | Lookup returns id. Bind-then-read still returns `tenant_id`. | Critical for a second tenant. |
| SQLite source integrity | Open | PASS | Live file identified. Drift explained. New snapshot verified. | High, closed for this snapshot. The live file can move again. |
| Snapshot process | Open | PASS | Backup API, checksum, integrity, inventory. | High, closed for the procedure. |
| Finance source records | Open | FAIL as business proof | Source, snapshot, and rehearsal are all zero. | Critical. Cannot prove quote, invoice, payment, or expense migration. |
| Ticket source records | Open | FAIL as business proof | Source, snapshot, and rehearsal are all zero. | Critical. Cannot prove ticket migration. |
| Migration exclusions | Open | PASS | No row-bearing table omitted. 11 type warnings, equal counts. | Medium. |
| File ownership | Open | PARTIAL | Model and new-file paths exist. 26 files have no document row. | High. |
| File isolation | Open | PARTIAL | Synthetic path tests passed. Existing files not assigned. | High. |
| Migration reconciliation | Open | PASS | 1039 = 1039, no mismatches. Empty finance and tickets included. | High for the rows that exist. |
| Backup and restore | Open | PASS | New dump and `protrack_phase10_restore`. Lab RTO only. | High for the lab copy. |

## 19. Remaining risks

1. **Shared application credential.** Anyone who can connect as `protrack_app` and who knows a user id or job id can enter that tenant. Email lookup supplies the user id. Closing this needs a secret the application role cannot forge. A second role whose password lives in the same process does not close it.
2. **Empty finance and ticket tables.** There is nothing to reconcile. A later appearance of rows needs a new snapshot. Do not invent rows.
3. **Unowned files.** 26 document files, plus import and company files, have no tenant ownership that can be proved. Do not guess, move, or delete them.
4. **Live SQLite keeps moving.** Journal mode is `delete`. Any use of the application after the snapshot changes the operational file. The snapshot, not the live file, is the rehearsal input.
5. **Type-review warnings.** Eleven tables store values whose declared types differ. Counts match. A later check should confirm UUID and enum meaning if those columns are audited again.
6. **Full regression not run.** Frontend build and the long SQLite suite were not part of this pass.
7. **API keys.** A key that only calls `set_tenant_id` no longer establishes a PostgreSQL tenant. That path fails closed. It was not re-tested as a product feature.

## 20. Recommended next phase

Do not start Phase 11 as an approval package yet.

Phase 11 was defined as a written go/no-go after the blockers were closed. They are not closed. The next work is still remediation:

- Decide, in writing, whether the single-company deployment accepts `protrack_bind_user` as the trust boundary. If it does not, the bind has to require a credential the application role cannot forge.
- Leave finance and ticket proof open until the source actually contains those rows, or formally accept that this company has none.
- Review the unverified files one by one before any file migration.
- Take a new snapshot at the start of any later rehearsal. Do not reuse this file if the application has been used since 2026-11-27T14:50:13Z.

A production cutover still requires a separate written authorization, a write freeze, a fresh snapshot, and a restore drill on the target. This phase did not do any of those.

## Acceptance checklist

- [x] Tenant binding by UUID blocked for the application role. Residual user/job bind documented.
- [x] Identity disclosure investigated. Residual bind-then-read documented and not claimed as fixed.
- [x] Threat model documented.
- [x] Runtime role tested without superuser or `BYPASSRLS`.
- [x] SQLite source identified and integrity checked.
- [x] Snapshot procedure created and verified, with a recorded checksum.
- [x] Finance and ticket investigation completed. Both are empty.
- [x] Migration exclusions reviewed.
- [x] Document model confirmed. No duplicate table added.
- [x] File inventory completed. Ownership not assigned where it cannot be proved.
- [x] Synthetic file-path isolation tested.
- [x] Isolated baseline `protrack_phase10` loaded and reconciled.
- [x] Backup and restore executed into `protrack_phase10_restore`.
- [ ] Full regression suite.
- [ ] Authenticated UI proof of finance, tickets, and real-user login.
- [ ] Existing uploads tied to tenant-owned rows.
- [x] No production cutover.

Phase 10 is **incomplete**. ProTrack is not production-ready and not SaaS-ready.
