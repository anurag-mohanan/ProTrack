# Phase 8 production readiness

Phase 8 did not cut over, did not modify `protrack.db`, and did not drop or stamp a database. The recommendation is **NO-GO**.

Lab PostgreSQL is `127.0.0.1:54329`. The migration role was used only for `alembic upgrade`. Application tests used `protrack_app`, which is not superuser and does not have `BYPASSRLS`.

## Tenant-context security

Policies no longer read `app.current_tenant_id`. They call `protrack_active_tenant()`, which reads `tenant_runtime_bind` for `pg_backend_pid()`. `protrack_app` has no privilege to insert into that table. A direct `set_config` no longer makes another tenant's rows visible. An invalid tenant id is rejected. A missing bind matches no rows. The bind is set again at the start of each transaction and cleared when the request has no tenant.

HTTP still rejects an `X-Tenant-Id` that does not match the signed-in user. Login binds with `protrack_bind_user`. A background job binds with `protrack_bind_job` from the job row, not from a client header.

### Threat 1

Accidental queries without a tenant see nothing. A custom setting left on a pooled connection does not select a tenant. Rollback of the transaction that called the bind function removes that bind.

### Threat 2

`protrack_app` can still call `protrack_bind_tenant` with a tenant id. A compromised application process that is allowed to run as this role can still choose a tenant. PostgreSQL cannot take that privilege away while the same role also has to serve startup, API keys, and the worker. Closing that requires a database credential the API process does not hold, or a token secret that only the database can verify. Neither was added. A second role whose password sits in the same process would not change the boundary.

## Identity lookup

`protrack_auth_lookup_email`, `protrack_auth_lookup_id`, and `protrack_auth_lookup_subject` now return only `id`. They remain `SECURITY DEFINER`, `search_path=public`, owned by `protrack_migrator`, and executable by `protrack_app`. They do not return `tenant_id`.

A caller that can also execute `protrack_bind_user` can bind that user and then read the user row, including `tenant_id`. The one-step email-to-tenant result is gone. The two-step path remains.

## Databases

Inventory on `127.0.0.1:54329` as `protrack_migrator`:

| Database | Revision before | Action |
|---|---|---|
| postgres | none | left alone |
| protrack_loader_fk4 | none | left alone, 4 tables |
| protrack_loader_synth | none | left alone, 2 tables |
| protrack_loader_uuid | none | left alone, 2 tables |
| protrack_loader_uuid2 | none | left alone, 2 tables |
| protrack_auth_synth | 002_auth_lookup | upgraded to 003_tenant_bind |
| protrack_empty | 002_auth_lookup | upgraded to 003_tenant_bind |
| protrack_phase4 | 002_auth_lookup | upgraded to 003_tenant_bind |
| protrack_rehearsal | 002_auth_lookup | upgraded to 003_tenant_bind |

The four loader databases are fixture sandboxes from earlier loader tests. They have no `alembic_version`. Stamping them would claim a schema they do not have. They were not dropped and were not upgraded. They are not application databases and must not be used as one.

Alembic head is `003_tenant_bind`. Startup still refuses a PostgreSQL database that is not at that head.

## Synthetic workflows

`protrack_phase4` is synthetic. It is not the Prosohm snapshot. The authenticated workflow test passed as `protrack_app`: login, quote, invoice line, payment line, expense, and ticket, including Tenant B not seeing Tenant A's quote, asset, course, customer, or ticket. The RLS matrix on that database passed after the policy predicate changed to `protrack_active_tenant()`.

`protrack_rehearsal` still has no quote, invoice, payment, expense, or ticket rows from the SQLite snapshot. Those workflows were not proved on migrated Prosohm data.

## File storage

New document files are stored under `uploads/documents/tenants/<tenant id>/...`. The tenant id comes from the request context, which comes from the authenticated user. The file name is stripped to a base name. `..` and a key that points at another tenant directory are rejected. Existing keys that are not under `tenants/` still resolve for the row that owns them, so current files keep working. They were not moved.

Download still requires the document row, which row-level security hides from another tenant. The directory is not the authorization check.

Company logos and one-off import scratch files are not in the tenant directory. Import scratch files live under the temp directory and are not a tenant archive.

### File migration plan

1. Back up `uploads/documents` before any move.
2. For each `document_assets` row, confirm `tenant_id` and that the current file exists.
3. Copy the file into `tenants/<tenant_id>/...` and update `storage_key` in the same tenant's transaction.
4. Leave a row unmoved when `tenant_id` is missing or the file is missing. Do not assign a tenant to fill the gap.
5. Keep the old file until a second check opens the new path for that tenant and a different tenant still cannot resolve it.
6. Restore by copying the backup back and restoring the previous `storage_key` values.

That move was not run.

## Tests

Passed in this phase:

- Document path unit tests.
- PostgreSQL tenant-context test: `set_config` does not reveal customers, and `protrack_app` cannot insert into `tenant_runtime_bind`.
- RLS runtime tests on `protrack_empty` as `protrack_app`.
- RLS catalog test on `protrack_empty`.
- RLS matrix on `protrack_phase4`.
- Synthetic quote, invoice, payment, expense, and ticket workflow on `protrack_phase4`.
- SQLite auth, tenant-filter, ticket, access-control, and production-security tests after request logging stopped refreshing an expired user.

The full SQLite suite was started and stopped because it is too slow for one pass. It is not claimed as fully green. Frontend build was not run. No production backup was taken or restored in this phase.

## Readiness

| Category | Assessment |
|---|---|
| Tenant-context security | PASS WITH CONDITIONS |
| Identity lookup security | PASS WITH CONDITIONS |
| Database role architecture | PASS WITH CONDITIONS |
| RLS | PASS |
| Alembic management | PASS WITH CONDITIONS |
| Loader database consolidation | PASS WITH CONDITIONS |
| PostgreSQL migration architecture | PASS WITH CONDITIONS |
| Quote workflow | PASS WITH CONDITIONS |
| Invoice workflow | PASS WITH CONDITIONS |
| Payment workflow | PASS WITH CONDITIONS |
| Expense workflow | PASS WITH CONDITIONS |
| Ticket workflow | PASS WITH CONDITIONS |
| Tenant-isolated file storage | PASS WITH CONDITIONS |
| File isolation tests | PASS WITH CONDITIONS |
| Authentication | PASS WITH CONDITIONS |
| Production configuration | PASS WITH CONDITIONS |
| Background jobs | PASS WITH CONDITIONS |
| Regression testing | PASS WITH CONDITIONS |
| Backup and recovery | NOT TESTED |
| Monitoring and logging | PASS WITH CONDITIONS |
| Deployment architecture | PASS WITH CONDITIONS |
| Rollback plan | PASS WITH CONDITIONS |

Conditions: the shared application role can still call `protrack_bind_tenant`. Identity lookup no longer returns the tenant, but bind-then-read still does. Loader databases stay outside Alembic on purpose. Workflow proof is synthetic. New files are tenant-prefixed; existing files were not moved. Backup was not re-run.

## Go / No-Go

**NO-GO.**

A compromised `protrack_app` session can still name a tenant through `protrack_bind_tenant`. That is a critical isolation limit for a single shared application role. Quote, invoice, payment, expense, and ticket behaviour is proved on synthetic rows, not on the migrated Prosohm snapshot, because that snapshot has none of those rows. Existing uploaded files are not separated on disk. Signup and billing were not built, and this phase does not authorize a cutover.

Reconsider only after all of the following exist:

- Evidence that the application process cannot call a function that accepts an arbitrary tenant id. The usual shape is a bind token checked with a secret the application role cannot read, or a separate database role the API process does not hold.
- A file inventory and a tested copy of existing documents into tenant directories, with rows that have no tenant left unassigned.
- A fresh backup and restore of the PostgreSQL database that would be cut over.
- A separate written approval for Phase 9. This document is not that approval.
