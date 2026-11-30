# Phase 11 — Trust boundary, data evidence, and file audit

Phase 11 did not cut over. The live SQLite file was opened read-only. No production file was modified. No new snapshot was taken. No Finance or Ticket row was created.

**Decision: the single-company `protrack_bind_user` boundary is accepted as a residual risk. It is not accepted for a second tenant.** Finance and ticket transaction tables are verified empty in the current source. No upload is eligible for a future file migration.

ProTrack is not production-ready and not SaaS-ready. This phase does not authorize Phase 12 to approve a cutover.

## Decision record 1 — Tenant trust boundary

**Decision: ACCEPT for the current single-company deployment. Do not treat this as a fix.**

Option B was not implemented. A second database role whose password sits in the same API process would still be able to bind any user the process can name. A bind that checks a password or session secret inside PostgreSQL, with that secret unreadable by `protrack_app`, would be an authentication redesign. That redesign was not started. Acceptance is the written decision, and it leaves the impersonation path in place.

### Architecture, as implemented

Inspected in `alembic/versions/004_restrict_bind.py`, `app/db/pg_rls.py`, `app/db/auth_lookup.py`, and `app/services/job_queue.py`. Confirmed on `protrack_empty` at `127.0.0.1:54329` as `protrack_app` (not superuser, `rolbypassrls` false, revision `004_restrict_bind`):

| Function | Owner | `protrack_app` may execute | What it accepts |
|---|---|---|---|
| `protrack_bind_tenant(uuid)` | `protrack_migrator` | No | A tenant UUID. Rejected for the runtime role. |
| `protrack_bind_user(uuid)` | `protrack_migrator` | Yes | Any user UUID. Active, not archived, not deleted. No password check. |
| `protrack_bind_job(uuid)` | `protrack_migrator` | Yes | Any job UUID. No proof the caller owns the job. |
| `protrack_auth_lookup_email(text)` | `protrack_migrator` | Yes | An email. Returns `id` only, at most two rows. |
| `protrack_next_queued_job_id()` | `protrack_migrator` | Yes | No tenant argument. Returns one queued job id. |
| `protrack_clear_tenant_bind()` | `protrack_migrator` | Yes | Clears the backend bind. |

`protrack_bind_user` reads `users.tenant_id` as a security-definer function and calls `protrack_bind_tenant` internally. The function returns void. The application then reads the user row under RLS, which reveals `tenant_id`. An unknown user id raises SQLSTATE 42501. That rejection was confirmed.

RLS policies compare `tenant_id` to `protrack_active_tenant()`, which reads `tenant_runtime_bind` for `pg_backend_pid()`. The application role cannot insert that row. `set_config('app.current_tenant_id', ...)` does not select a tenant. `set_rls_guc` ignores a tenant id in process memory. It binds from the job id, then the user id, otherwise it clears.

Each PostgreSQL transaction calls the bind again at `after_begin`. The pool does not commit on checkout. A missing user and job clears the bind, so a reused connection does not keep the previous tenant unless the next request sets a user or job id. Rollback removes an uncommitted bind change. A committed bind row remains until the next transaction clears or replaces it.

Login stores the user id in the JWT. The next request looks up that id and calls `protrack_bind_user`. A token tenant that disagrees with the user row clears the bind. Background jobs call `protrack_bind_job` for the job id, or claim the oldest queued job without naming a tenant. Raw SQL and relationship loads use the same policies. They do not bypass a cleared bind. They also do not stop a session that has already called `protrack_bind_user` for someone else.

### What the database trusts

The database trusts the `protrack_app` role. It trusts that a caller of `protrack_bind_user` is allowed to become that user. It trusts that a caller of `protrack_bind_job` is allowed to enter that job's tenant. It does not trust a client-supplied tenant UUID. It does not trust `app.current_tenant_id`. It does not check the user's password inside the bind function.

The trusted component is the API process that holds the `protrack_app` credential and mints JWTs with `PROTRACK_SECRET_KEY`.

### Threat model

| Threat | Result under this decision |
|---|---|
| Cross-tenant read with no bind, or with `set_config` | Blocked. Unbound reads match no rows. |
| Naming a tenant UUID | Blocked for `protrack_app`. |
| Naming another user's UUID | Not blocked. The runtime role can impersonate that user. |
| Email lookup, then bind | Not blocked. Lookup returns the id. Bind opens that tenant. |
| Stolen `protrack_app` credential | Full impersonation of any known user or job. |
| Background job id | `protrack_bind_job` enters that job's tenant. |
| Connection reuse | Cleared when the next transaction has no user and no job. |
| ORM and raw SQL | Follow the bind. They do not add a second check. |

### Why this is accepted, and where it stops

The operational database has one tenant, Prosohm. The application process is already the place that checks passwords and issues tokens. For that single company, database-enforced tenant choice does not add a second company to protect. The compensating controls are: the database credential stays on the server, `protrack_bind_tenant` stays revoked, inactive users cannot be bound, and HTTP login stays a generic failure.

This acceptance does not remove the vulnerability. It is not appropriate for a commercial multi-tenant product. A second tenant must not be added until bind requires a credential `protrack_app` cannot forge. Required future control: database-side verification of a secret the API role cannot read, or an equivalent design, before any second tenant.

### Verification

`tests/test_pg_tenant_context.py`, the pooled-connection runtime test, and the background-job runtime test passed on 2026-11-30 as `protrack_app`. They show the accepted behavior: custom settings do not select a tenant, direct tenant bind is denied, a real user bind works, an unknown user is rejected, a pooled connection does not keep the previous tenant, and a job runs in its own tenant. The tests also show the residual: after a successful user bind, `tenant_id` can be read.

## Decision record 2 — Finance and Ticket evidence

**Decision: transaction tables are `VERIFIED_SOURCE_EMPTY`. Policy and settings rows are present and are not transactions.**

### Source

The current source was read on 2026-11-30 with `mode=ro` and `query_only`. It was not modified.

| Check | Result |
|---|---|
| Path | `C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db` |
| Size | 7,417,856 bytes |
| Modified | 2026-11-27T13:00:12Z |
| SHA-256 | `10234a749deecbc6f63ac474a2e0b36237360ba123f24697ad1b5337a29a3162` |
| Integrity | `ok` |
| Foreign keys | 0 violations |
| Journal | `delete` |

That hash is the same hash recorded when the Phase 10 snapshot was taken at 2026-11-27T14:50:13Z. The live file has not changed since that snapshot. The snapshot was used only as a comparison. The counts below were read from the live file. No new snapshot was created. The snapshot remains historical: the next write to the live file makes it stale.

The Phase 10 rehearsal loaded these same counts into `protrack_phase10` (1,039 rows, 0 failed). Empty tables were not skipped by the loader. There is no second `.db` in the project directory.

### Finance and Ticket decisions

Invoices are `quote_invoice_lines`. Payments are `quote_payment_lines`. There is no separate invoices or payments table.

| Domain | Table | Live count | Snapshot count | Migration evidence | Decision |
|---|---|---:|---:|---|---|
| Finance | quotes | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | quote_revisions | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | quote_invoice_lines | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | quote_payment_lines | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | quote_payment_milestones | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | quote_balance_closures | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | expenses | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | budgets | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_plans | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_plan_lines | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_planning_scenarios | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_loans | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_loan_repayments | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_investments | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_investment_income | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_overdraft_facilities | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_od_interest_charges | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | finance_cash_positions | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | customer_payment_milestones | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Finance | company_finance_settings | 1 | 1 | Settings row, not a transaction | `VERIFIED_SOURCE_DATA_PRESENT` |
| Ticket | tickets | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Ticket | ticket_comments | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Ticket | ticket_assignment_history | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Ticket | ticket_notification_log | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Ticket | ticket_category_routes | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Ticket | ticket_routing_rules | 0 | 0 | Loaded as 0 | `VERIFIED_SOURCE_EMPTY` |
| Ticket | ticket_sla_policies | 4 | 4 | Policy templates, not tickets | `VERIFIED_SOURCE_DATA_PRESENT` |
| Ticket | ticket attachments | No attachment table with rows | — | No file rows | `VERIFIED_SOURCE_EMPTY` |

Every listed table has primary key `id`, a `tenant_id` column, and foreign keys where the schema defines them. Absence is the absence of rows, not a tenant filter and not a loader skip. Customers (9) and projects (24) remain present and are unchanged from Phase 10.

This company has no quote, invoice, payment, expense, or ticket rows in the verified database as of this read. A later rehearsal must count the live file again. These zeros are not permission to invent rows.

## Decision record 3 — File migration eligibility

**Decision: zero files are eligible. None were assigned a tenant.**

Storage was counted, hashed, and left in place. Names are not listed in this record. The path-level inventory is `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase11-file-audit.json`.

`document_assets` has 0 rows. The documents API stores a tenant-owned row, then writes `uploads/documents/tenants/<tenant id>/...`. Download loads that row, checks entity access, and rejects `..`, absolute keys, and another tenant's directory. There is no delete or replace route on the documents API. Listing without an entity requires an unrestricted data scope. New writes already follow that model. The files already on disk do not.

`timesheet_import_history` has 5 non-empty filenames. None of those names are present as a file name under `uploads/`. Those are missing references, not proof of ownership for the files that do exist.

| Category | Count | Migration eligible | Remediation |
|---|---:|---:|---|
| Verified | 0 | 0 | None qualify. A future file needs a document row, a file on disk, an owner, and a tenant. |
| Unverified | 208 | 0 | Every on-disk file lacks a document row and a proved tenant. |
| Orphaned | 208 | 0 | Same files. No database document reference. |
| Missing | 5 | 0 | Import-history filenames with no matching file. Do not invent the file. |
| Duplicate | 28 files in 2 hash groups | 0 | Content duplicates inside the orphaned set. Do not delete either copy. |
| Restricted | 208 | 0 | Held out of migration until a person matches each file to a business record. |

Folder counts: `documents` 26, `company` 2, `it_data_import` 92, `it_migration` 87, one report-preview workbook. Phase 10 saw 26 document files. The count is unchanged.

Remediation, later and manual: match each file to a business record, then create a tenant-owned `document_assets` row only when the match is certain. Do not guess a project, a ticket, a user, or a tenant. Do not migrate the 208 files. Do not delete orphans, duplicates, or the 5 missing names.

`tests/test_document_tenant_paths.py` passed. It uses synthetic bytes in a temporary directory for tenant prefix, path escape, and cross-tenant keys. An HTTP upload, download, and delete session for two tenants was not run. The documents API has no delete route to test.

## Snapshot validity

The Phase 10 snapshot `protrack-phase10-snapshot.db`, taken 2026-11-27T14:50:13Z, SHA-256 `608e02be5f2b4d35fc38d9d8e9e8fb0632a66ad5dca6250954dea0fc50b8834a`, is a historical copy. On 2026-11-30 the live file still has the source hash from that backup, so the copy still matches the file as it sits today. It is not a standing authorization to rehearse later. The next live write requires a new read-only snapshot. A new snapshot was not created in this phase. A snapshot is not cutover approval.

A future rehearsal must record a new source hash, a new snapshot hash, both timestamps, integrity, and a source inventory, and it must leave the snapshot unchanged for the duration of that rehearsal.

## Regression

Executed and passed:

- `tests/test_pg_tenant_context.py`
- `tests/test_pg_rls_runtime.py::test_pooled_connection_does_not_keep_tenant`
- `tests/test_pg_rls_runtime.py::test_background_job_uses_job_tenant`
- `tests/test_document_tenant_paths.py`

No application code was changed, so the full suite was not re-run. Frontend build was not run. Coverage that was not executed is not claimed.

## Blocker matrix

| Blocker | Previous | Phase 11 | Evidence | Remaining risk |
|---|---|---|---|---|
| `protrack_bind_user` trust boundary | Open | Accepted | ADR above. Privilege check and tests. | High if a second tenant is added. Accepted only for one company. |
| Tenant identity security | Open | Partial | Lookup returns id. Bind-then-read still shows `tenant_id`. | Same residual. |
| Finance data evidence | Open | Pass as verified empty | Live read, hash unchanged, rehearsal loaded zeros. | No business proof of quotes, invoices, payments, or expenses. |
| Ticket data evidence | Open | Pass as verified empty | Live read. Four SLA policy rows are templates. | No business proof of tickets. |
| File audit | Open | Pass | 208 files classified, 0 eligible. | Files stay unverified. |
| File ownership | Open | Partial | New writes are tenant-owned. Existing files have no row. | Do not migrate them. |
| File migration eligibility | Open | Pass | Eligible count is 0. | A future migration must exclude all 208 until reviewed. |
| Snapshot validity | Historical | Pass for today | Live hash equals the Phase 10 source hash. | Stale after the next write. |

## Remaining risks

The accepted bind still lets the application role impersonate any user or job it can name. Finance and ticket workflows have no source rows to prove. All 208 uploads are ineligible. The snapshot matches the live file only while that file stays at the recorded hash. Cutover still needs a separate written authorization, a write freeze, a fresh snapshot, a backup, a restore drill, and a go/no-go decision.

## Recommended next phase

Phase 12, cutover readiness review, is not justified yet. The trust boundary is accepted only for one company, the finance and ticket proofs do not exist because the tables are empty, and no file may be migrated. A readiness review can start only after those limits are written into the cutover conditions: one tenant, no claim of finance or ticket data, and no file migration. Even then, Phase 12 would prepare an approval. It would not be the cutover.

## Acceptance checklist

- [x] `protrack_bind_user` inspected and the trust boundary written down.
- [x] Formal decision: accepted for one company, rejected for a second tenant.
- [x] Security tests of that accepted behavior passed as `protrack_app`.
- [x] Finance and ticket tables counted on the current source and classified.
- [x] File inventory, classification, and eligibility completed. Eligible count is 0.
- [x] File architecture reviewed. No rewrite. Path tests passed.
- [x] Snapshot validity recorded. No new snapshot.
- [x] No live cutover, no source modification, no production file change.
- [ ] HTTP upload and delete for two tenants. No delete route exists, and that session was not run.
- [ ] Full regression suite and frontend build.

Phase 11 is complete as a decision and evidence phase. It is not a production-readiness claim.
