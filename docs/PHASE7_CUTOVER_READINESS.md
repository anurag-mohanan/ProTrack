# Phase 7 cutover readiness

This is a plan and a local validation record. It is not a cutover. The live SQLite file was not migrated again, and the running ProTrack application was not pointed at PostgreSQL.

ProTrack is not production-ready and not SaaS-ready.

## Tenant context

Authentication sets `app.current_tenant_id` for the current transaction from the user row, or from the job row for a background job. A client `X-Tenant-Id` header cannot select a tenant. An empty or invalid setting matches no tenant rows. The setting does not survive commit, rollback, or the next checkout from the pool.

That protects mistakes: a forgotten filter, raw SQL on the request session, a relationship load on that session, and a job that forgets its tenant.

It does not protect a process that is allowed to run as `protrack_app`. That role can call `set_config` itself. PostgreSQL has no grant that reserves a custom setting for one function. A shared application role that can run SQL can choose any tenant id it knows.

Closing that boundary requires database roles whose credentials the application process does not hold, one role per tenant or an external broker that issues a tenant-scoped connection. That change is not in this phase. No claim is made that the custom setting verifies identity inside the database.

## Identity functions

`protrack_auth_lookup_email(text)`, `protrack_auth_lookup_id(uuid)`, and `protrack_auth_lookup_subject(text)` are `SECURITY DEFINER`, owned by `protrack_migrator`, with `search_path` fixed to `public`. `EXECUTE` is granted to `protrack_app`. Each returns only `id` and `tenant_id`, at most two rows. There is no dynamic SQL.

`protrack_record_auth_event` inserts a fingerprint and a fixed reason code. `protrack_app` cannot select `auth_security_events`.

HTTP login stays a generic 401. A SQL session using `protrack_app` can still learn the tenant for an email by calling the lookup. Taking `tenant_id` out of the result would not close that path: the same role could bind the tenant and read the user row. A separate authentication role was not introduced, because the API process would store both passwords and a compromised process would still call both. The residual risk stands.

## Loader databases

Host `127.0.0.1`, port `54329`. None of these were dropped, stamped, or merged.

| Database | Alembic | Role in the suite | Decision |
| --- | --- | --- | --- |
| `protrack_loader_synth` | none | Synthetic loader test | Leave. Two fixture tables. Not an application database. |
| `protrack_loader_uuid` | none | UUID loader test | Leave. |
| `protrack_loader_uuid2` | none | UUID loader test | Leave. |
| `protrack_loader_fk4` | none | Foreign-key orphan test | Leave. Parents and children only. |

Alembic remains authoritative for `protrack_empty`, `protrack_auth_synth`, `protrack_phase4`, and `protrack_rehearsal`, all at `002_auth_lookup`. Stamping the loader fixtures would claim a revision their schemas do not match. The production lifecycle does not use them.

## BLOB UUIDs and enums

The eleven reconciliation warnings come from declared SQLite types, not from stored values. On the Phase 6 snapshot, every non-null value in those columns has storage class `text`. UUID values are 32 hex characters. There are no 16-byte blobs. Nulls stay null. PostgreSQL foreign keys on the rehearsal database already matched.

| Table | Columns | Decision |
| --- | --- | --- |
| `activities` | `entity_type`, `action` | Text stored as PostgreSQL enums. Loaded values were accepted. No case folding. |
| `contacts` | `contact_type_id` | 32-hex text, or null, to `uuid`. |
| `customers` | four default-id columns | 32-hex text, or null, to `uuid`. |
| `milestones` | `status`, `assigned_user_id` | Status text to enum. Assigned user is null in all 168 rows. |
| `notifications` | `notification_type`, `entity_type` | No rows. Declared enum types only. |
| `project_template_milestones` | `default_assigned_user_id` | Null in all 100 rows. |
| `project_templates` | `default_team_id` | Null in all 14 rows. |
| `projects` | `id` and the other id columns, `health` | Ids are 32-hex text. `health` is text length 5 and was accepted by the enum. |
| `timesheet_entries` | ids and `work_category` | Ids are 32-hex text or null. Category is text length 14. |
| `timesheets` | `status` | Text lengths 5 and 8, accepted by the enum. |
| `users` | nullable id columns | 32-hex text or null. |

The loader hyphenates 32-character hex and passes an already hyphenated value through. A real 16-byte blob, if one appears in a later snapshot, is formatted in RFC byte order. Any other byte length is rejected and the row fails. New ids are not generated for existing rows.

Counts on `protrack_rehearsal` remain 1,039 to 1,039 from Phase 6. This check did not reload the database.

## Business workflows on migrated data

`protrack_rehearsal` as `protrack_migrator`, port 54329:

| Table | Rows |
| --- | --- |
| `quotes` | 0 |
| `quote_invoice_lines` | 0 |
| `quote_payment_lines` | 0 |
| `expenses` | 0 |
| `tickets` | 0 |

The live snapshot has no quote, invoice, payment, expense, or ticket records. Those workflows cannot be demonstrated on migrated business data. Phase 4 already exercised the same API routes with synthetic rows on `protrack_phase4`. That is not a substitute. No synthetic financial rows were inserted into the rehearsal copy for this phase, and no migrated row was edited.

Projects (24), customers (9), contacts (5), timesheets (4), and training courses (5) were read through the API in Phase 6.

## Deployment architecture

Keep one application process and one PostgreSQL instance. Prosohm does not need a second region or a Kubernetes cluster for the first production cutover.

- The React build is static files behind the same TLS host as the API, or a separate host that only serves the build.
- The API is one FastAPI process, or two behind a reverse proxy if a restart must overlap. It connects only as `protrack_app`.
- Alembic runs as `protrack_migrator` before the API starts, from the deployment job, not from application startup.
- Background jobs stay in-process on the API until job volume needs a second process. That process also uses `protrack_app` and sets the tenant from the job row.
- PostgreSQL listens on a private address. The API is the only client.
- Uploads stay on one disk, `PROTRACK_UPLOAD_DIR`, backed up with the database. Downloads go through the API. The upload directory is not a public static route.
- Mail uses the SMTP settings already stored encrypted with `PROTRACK_ENCRYPTION_KEY`.
- Secrets live in the service environment, not in the repository. The development signing key and an empty encryption key already stop a production or staging boot. This phase also stops that boot when `INTERNAL_RELEASE` is true, when `DATABASE_URL` is not PostgreSQL, or when the URL uses `protrack_migrator` or `protrack_bootstrap`.

## Files

`DocumentAsset` rows are tenant-scoped through row-level security. Download checks the entity as well as the row. The file path is `documents/{entity_type}/{entity_id}/{id}_{name}`. It does not contain the tenant id. Guessing a URL does not serve the file, because the directory is not public. A person with access to the disk can read every tenant's files. Backup must include this directory. File bytes were not migrated in the rehearsal.

## Backup and recovery

For production: a daily custom-format `pg_dump` as the migration role, plus a copy of the upload directory, kept 30 days, encrypted at rest, restored onto a spare database once a quarter. Recovery point is the last successful dump. Recovery time is the restore plus the API restart. Alert if the dump job fails or the file is empty.

The Phase 6 rehearsal already dumped `protrack_rehearsal`, restored it to a separate database, and saw 24 projects on both sides. That restore database was removed. The rehearsal database and the SQLite snapshot were kept. This phase did not drop a database and did not restore over `protrack_rehearsal`.

## Monitoring and logging

Use the existing `/health` check for process and database. Add four alerts a single operator can run: health failing, disk over 80 percent, a backup job non-zero, and a jump in HTTP 500 or login 401. Application logs must keep the current rule: no passwords, tokens, or raw exception text to the client. Tenant id may be logged on an authenticated request. Email addresses are not logged on failed login. No new monitoring product is required before cutover. A hosted metrics agent can wait until there is a second operator.

## Deployment and rollback

1. Confirm `PROTRACK_ENV`, secrets, `INTERNAL_RELEASE=false`, and an application-role `DATABASE_URL`.
2. Dump the target database and copy the upload directory.
3. Run `alembic upgrade head` as `protrack_migrator`.
4. Start the API as `protrack_app`. Startup must not create tables.
5. Check `/health`, login, one project, one timesheet, and one customer.
6. Watch errors for the agreed window.

Roll the application back to the previous build if the new build cannot talk to the schema that is already applied. Do not assume `alembic downgrade` is safe: current revisions refuse downgrade. Schema rollback is restoring the dump taken in step 2. Application rollback after a destructive migration is a restore, not a redeploy.

## Cutover plan

Do not run these steps as part of Phase 7.

Preconditions: the tenant-role decision is accepted in writing, the identity-function risk is accepted in writing, a fresh snapshot has zero unexplained count gaps, and the empty quote, invoice, payment, expense, and ticket tables are confirmed again on that snapshot. File copy is included. A backup of SQLite and of PostgreSQL exists before writes stop.

Sequence: stop writes, SQLite backup API snapshot, record size and SHA-256, load into a new PostgreSQL database as `protrack_migrator`, reconcile counts and foreign keys, copy the upload directory, point a new API process at `protrack_app` on that database, run the read checks, then switch the public name. Keep the SQLite snapshot read-only.

Rollback if login, project list, or timesheet list fails, or if any reconciled count drifts. Switch the name back to the SQLite process. Do not write the PostgreSQL copy back into SQLite.

## Readiness

| Category | Status |
| --- | --- |
| Tenant-context security | FAIL for a compromised `protrack_app`. PASS WITH CONDITIONS for application mistakes. |
| Identity function security | PASS WITH CONDITIONS. HTTP stays generic. SQL lookup still returns `tenant_id`. |
| PostgreSQL role architecture | PASS WITH CONDITIONS. Runtime and migration roles are separate. One shared runtime role remains. |
| RLS | PASS on the rehearsed schema and the earlier matrix. |
| Alembic management | PASS for application databases. |
| Loader database consolidation | PASS WITH CONDITIONS. Inventoried and left outside Alembic on purpose. |
| BLOB UUID conversion | PASS. Stored values are 32-hex text. Sixteen-byte blobs are now rejected unless they are exactly 16 bytes, which are formatted in RFC order. |
| Enum conversion | PASS WITH CONDITIONS. Loaded text matched the PostgreSQL labels. No separate mapping table. |
| Migration reconciliation | PASS WITH CONDITIONS. Phase 6 counts match. Eleven warnings are declared types, not row diffs. |
| Quote, invoice, payment, expense, ticket workflows | NOT TESTED on migrated business rows. Those tables are empty. |
| File storage security | PASS WITH CONDITIONS. API authorization holds. Disk access is not tenant-partitioned. |
| Production configuration | PASS WITH CONDITIONS. Production and staging refuse default secrets, `INTERNAL_RELEASE`, SQLite, and the migration role. The live service was not restarted. |
| Backup and recovery | PASS WITH CONDITIONS. Rehearsal restore was proven in Phase 6. Production backup is not running. |
| Monitoring and logging | PASS WITH CONDITIONS. Plan and current log rules. No new alert system was installed. |
| Deployment and rollback | PASS WITH CONDITIONS. Procedure written. Not executed on production. |
| Rollback | PASS WITH CONDITIONS. Rehearsal dump and restore succeeded. Downgrade of Alembic revisions is refused. |

## Remaining risks

- A process running as `protrack_app` can still choose another tenant.
- Identity lookup still reveals a tenant when called in SQL.
- The four loader databases stay outside Alembic.
- Quote, invoice, payment, expense, and ticket behavior is unproven on migrated business data because the snapshot has no such rows.
- Upload files are authorized in the API and not separated by tenant on disk.
- Signup, billing, and SaaS onboarding are not built.
