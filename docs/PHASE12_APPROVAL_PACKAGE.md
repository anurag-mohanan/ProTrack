# Phase 12 — Cutover readiness and approval package

This package prepares a human decision. It does not authorize, execute, or constitute a production cutover.

No file migration has been performed. No Finance records have been migrated. No ticket records have been migrated. Production write access was not enabled.

**Cutover recommendation: BLOCKED.** A GO cannot be issued. Every approval below is PENDING.

## A. Executive summary

ProTrack can be described for a future single-company cutover. It cannot be approved for one now.

Scope of any future cutover, if one is ever authorized: the existing Prosohm company only, from the SQLite file to a new PostgreSQL database, without the 208 unverified uploads and without a claim that quotes, invoices, payments, expenses, or tickets were migrated. Signup, billing, and a second tenant are out of scope.

Environment checked on 2026-11-30: live SQLite at `C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db`, local PostgreSQL lab on `127.0.0.1:54329`. The running application was not pointed at PostgreSQL.

Major risks: the application role can still bind a known user or job; finance and ticket source tables are empty; no upload is eligible to move; there is no written authorization, no write freeze, and no fresh snapshot taken under a freeze.

Critical blockers: CP-01 written authorization, CP-06 write freeze, CP-07 fresh snapshot at freeze time, CP-10 production-like restore, CP-11 rehearsed rollback, and the explicit acknowledgements that finance, tickets, and files are not in the cutover payload.

## B. Security assessment

Two different mechanisms were reviewed. They are not the same control.

### Administrator impersonation (application feature)

This is a legitimate Admin capability, not a development-only switch.

- `POST /api/v1/auth/impersonate/{user_id}` requires the Admin role.
- The caller cannot impersonate themselves.
- The target must be active and in the same tenant. A missing or cross-tenant user returns 404.
- The issued token expires with the normal access-token lifetime and carries `imp` (the administrator's id) plus the target as `sub`.
- `POST /api/v1/auth/stop-impersonation` returns a token for the original administrator only if that user is still active and still an Admin.
- The activity row records the administrator as the actor, the administrator id in `old_value`, and the target email in `new_value`.

Not added, because the Users page starts impersonation with no request body and that behavior is in production use: a mandatory reason string. The dialog asks the administrator to confirm the person. A reason field remains a future control, not a silent identity switch.

`tests/test_soft_launch_auth.py::test_admin_impersonation_flow` passed after the tenant and role checks.

### Database bind (not an administrator feature)

`protrack_app` can still call `protrack_bind_user(uuid)` or `protrack_bind_job(uuid)` for any known id. That is the Phase 11 accepted residual for one company. It is a production vulnerability if a second tenant is added or if the database credential leaves the server. This phase did not weaken it and did not reclassify it as an administrative feature. No production user or job was impersonated through it.

Other authorization facts, from prior verified tests and this review:

- `protrack_bind_tenant(uuid)` is not executable by `protrack_app`.
- `X-Tenant-Id` must match the signed-in user or the request is rejected.
- Unbound PostgreSQL sessions see no tenant rows.
- Document download checks the document row and entity access, then rejects path escape.

HTTP upload and delete across two tenants were not run. The documents API has no delete route. Marked NOT TESTED.

## C. Data readiness

### Snapshot

Re-read on 2026-11-30. Files were hashed. Nothing was written.

| Item | Evidence | Status |
|---|---|---|
| Live source | `protrack.db`, 7,417,856 bytes, mtime 2026-11-27T13:00:12Z, SHA-256 `10234a749deecbc6f63ac474a2e0b36237360ba123f24697ad1b5337a29a3162` | Matches the Phase 10 record |
| Snapshot | `%LOCALAPPDATA%\protrack-pg\rehearsal\protrack-phase10-snapshot.db`, mtime 2026-11-27T14:50:13Z, SHA-256 `608e02be5f2b4d35fc38d9d8e9e8fb0632a66ad5dca6250954dea0fc50b8834a` | File still present and unchanged |
| Method | SHA-256 of the whole file, compared with the recorded hashes. No row reload. | Pass for identity of these bytes |
| Limitation | The snapshot is historical. The next write to the live file makes it stale. It was not taken under a write freeze. | Not a cutover snapshot |

### Finance and tickets

Source rows for quotes, invoice lines, payment lines, expenses, and tickets are zero. `company_finance_settings` has one settings row. `ticket_sla_policies` has four templates. No Finance records have been migrated. No ticket records have been migrated. Validation of migrated business records cannot be claimed. A future cutover may proceed only if the approval states that these workflows have no source rows, or after a new source extract exists and is reconciled. Do not fabricate rows.

Future checklist, to be run only when source rows exist: record counts, field mapping, completeness, foreign keys, duplicates, monetary totals, ticket history, permissions, and audit trail. All of those items are NOT TESTED.

### Files

**NO FILE MIGRATION HAS BEEN PERFORMED.**

208 files remain ineligible (26 documents, 2 company, 92 IT import, 87 IT migration, 1 workbook). `document_assets` has 0 rows. Five import-history names have no file. A future file move needs a new inventory, sizes, metadata, owner, tenant, permissions, versions, links, duplicate handling, checksums, upload and download checks, recovery, and rollback. None of that is approved here.

## D. Operational readiness

Backup and restore checklist:

| Step | Phase 12 result |
|---|---|
| Backup creation | Prior lab dump exists: `protrack-phase10.dump`, 1,128,084 bytes, SHA-256 `4cae9f8f8702f18b4da2874be999d5019bb95afc0822764613c8346e8f547ce3`. Hash rechecked and unchanged. Not a new backup. |
| Backup integrity | Hash matches the Phase 10 record. PASS for that file. |
| Restore procedure | `pg_restore` into an empty database owned by `protrack_migrator`. Documented in Phase 10. |
| Restore environment | `protrack_phase10_restore` on `127.0.0.1:54329`. Not production. |
| Database consistency | Phase 10 counts matched on projects, customers, milestones, timesheets, quotes, tickets, expenses, users, documents. Not re-counted in Phase 12. |
| Application connectivity after restore | NOT TESTED. |
| Tenant integrity after a new restore | NOT TESTED in Phase 12. Phase 10 app-role read was on the source rehearsal database, not repeated on the restore. |
| RPO | The snapshot time, 2026-11-27T14:50:13Z, and only while the live hash is unchanged. |
| RTO | Phase 10 lab restore took 1.6 seconds for this database. Not a production RTO. |
| Who verifies | Unassigned. A named operator is a prerequisite. |
| Evidence required | Dump hash, restore database name, count comparison, and an application login against the restore. The login was not done. |
| Production restore | NOT TESTED. Not performed. |

Write freeze: not started. Rollback plan: required content is listed under CP-11 and is not signed. Monitoring and escalation owners are unassigned.

## E. Cutover prerequisites

| ID | Requirement | Category | Evidence required | Status | Risk | Approval |
|---|---|---|---|---|---|---|
| CP-01 | Written cutover authorization | Authority | Signed scope and date | NOT STARTED | Critical | PENDING |
| CP-02 | Defined cutover scope | Scope | In/out list | IN PROGRESS | High | PENDING |
| CP-03 | Single-tenant scope confirmed | Scope | Statement that only Prosohm moves | IN PROGRESS | High | PENDING |
| CP-04 | Tenant isolation validation | Security | Matrix below | IN PROGRESS | High | PENDING |
| CP-05 | Impersonation residual accepted in the cutover conditions | Security | Phase 11 decision plus this package | IN PROGRESS | High | PENDING |
| CP-06 | Write freeze procedure | Operations | Steps, owner, start and end | NOT STARTED | Critical | PENDING |
| CP-07 | Fresh snapshot under that freeze | Data | New file, new hash | NOT STARTED | Critical | PENDING |
| CP-08 | Snapshot integrity | Data | `integrity_check` and hash | NOT STARTED for the freeze copy. Current historical file rechecked. | Critical | PENDING |
| CP-09 | Backup of the cutover database | Operations | Dump hash | NOT STARTED for the cutover database. Lab dump rechecked. | High | PENDING |
| CP-10 | Restore validation | Operations | Isolated restore plus login | NOT TESTED in this phase | Critical | PENDING |
| CP-11 | Rollback plan | Operations | Who restores SQLite, how long, what is discarded | NOT STARTED | Critical | PENDING |
| CP-12 | Health checks | Operations | `/health` plus error-rate check | NOT STARTED | Medium | PENDING |
| CP-13 | User access checks | Security | Admin and a normal user can sign in | NOT TESTED against a cutover database | High | PENDING |
| CP-14 | Finance status acknowledged | Data | Written statement: no finance rows migrated | IN PROGRESS | High | PENDING |
| CP-15 | Ticket status acknowledged | Data | Written statement: no ticket rows migrated | IN PROGRESS | High | PENDING |
| CP-16 | File status acknowledged | Data | Written statement: no files migrated | IN PROGRESS | High | PENDING |
| CP-17 | Reconciliation procedure | Data | Count and key comparison after load | NOT STARTED for the freeze snapshot | High | PENDING |
| CP-18 | Monitoring plan | Operations | Who watches health and backups | NOT STARTED | Medium | PENDING |
| CP-19 | Incident escalation | Operations | Named contacts | NOT STARTED | High | PENDING |
| CP-20 | Go/no-go authority | Authority | Named human decision maker | NOT STARTED | Critical | PENDING |

Owner for every row: unassigned. Completion date: none. Dependency: CP-07 depends on CP-06; CP-08 and CP-09 depend on CP-07; CP-10 depends on CP-09; a GO depends on every critical row being APPROVED.

## F. Tenant isolation matrix

| ID | Scenario | Environment | Expected | Actual | Result | Severity |
|---|---|---|---|---|---|---|
| T-01 | Unbound SQL sees no tenant rows | Lab PostgreSQL, `protrack_app` | 0 rows | Shown in Phase 10 and Phase 11 | PASS | Critical |
| T-02 | `set_config` does not select a tenant | Same | 0 rows | Phase 11 tests | PASS | Critical |
| T-03 | `protrack_bind_tenant` denied | Same | Permission denied | Phase 11 privilege check | PASS | Critical |
| T-04 | Bind of another known user | Same | Succeeds. Accepted residual | Phase 11 test reads `tenant_id` after bind | PASS as designed, risk open | Critical if a second tenant exists |
| T-05 | Pooled connection does not keep the prior tenant | Lab, runtime tests | Empty after clear | Passed 2026-11-30 | PASS | High |
| T-06 | Background job uses its own tenant | Lab, runtime tests | Job tenant restored to caller after | Passed 2026-11-30 | PASS | High |
| T-07 | Admin impersonation stays in the caller tenant | SQLite test client | Same-tenant flow works | `test_admin_impersonation_flow` passed | PASS | High |
| T-08 | Cross-tenant admin impersonation | Not executed against live data | 404 | Code rejects a different `tenant_id`. No second live tenant was used | NOT TESTED on a live second tenant | High |
| T-09 | Document path escape and other-tenant key | Temporary directory | Rejected | `test_document_tenant_paths.py` passed previously this day | PASS | High |
| T-10 | HTTP upload or delete across tenants | Live environment | Not run | Forbidden by this phase | NOT TESTED | High |
| T-11 | `X-Tenant-Id` mismatch | Code review of `auth_deps` | 403 | Not re-executed as HTTP in this phase | NOT TESTED | Medium |

Preconditions for the lab rows: local PostgreSQL, application role, no superuser. Remediation for T-04 is the Phase 11 condition: do not add a second tenant until bind requires a secret the application role cannot forge.

## G. Risk register

| ID | Description | Severity | Probability | Impact | Mitigation | Status |
|---|---|---|---|---|---|---|
| R-01 | `protrack_app` can bind any known user or job | Critical | Low while one tenant and the credential stays on the server | Cross-tenant data if a second tenant exists | Accepted for one company only. Credential stays server-side. | Accepted, open for multi-tenant |
| R-02 | Admin impersonation without a typed reason | Medium | Medium | An admin session is hard to justify after the fact | Admin role, same tenant, audit row, token expiry. Reason text not required. | Open |
| R-03 | Empty finance and ticket source | High | Certain | Those modules cannot be proved | Exclude them from the success claim | Open |
| R-04 | 208 ineligible files | High | Certain | Wrong tenant or lost files if moved | Do not migrate them | Open |
| R-05 | Snapshot without a write freeze | High | Certain if the app keeps running | Cutover copy is stale | Freeze, then a new snapshot | Open |
| R-06 | No named go/no-go owner | Critical | Certain today | An unauthorized cutover | CP-20 | Open |
| R-07 | Restore not repeated in this phase | High | — | Restore steps may have drifted | Repeat on the freeze snapshot before any GO | Open |

Owners are unassigned.

## H. Go/no-go

Status values used: NOT STARTED, IN PROGRESS, BLOCKED, READY FOR REVIEW, APPROVED, REJECTED, NOT APPLICABLE.

The cutover decision is **BLOCKED**. It is not GO. It is not generated by this document. An authorized person may later mark it APPROVED only when every critical prerequisite has evidence and a recorded approval. Any open critical item in security, tenant isolation, backup, restore, or rollback keeps the decision BLOCKED.

This package itself may be read as READY FOR REVIEW. Reading it is not approval.

## I. Approval section

| Approval | Person | Status | Date |
|---|---|---|---|
| Technical | Unassigned | PENDING | — |
| Security | Unassigned | PENDING | — |
| Operations | Unassigned | PENDING | — |
| Business | Unassigned | PENDING | — |
| Cutover authorization | Unassigned | PENDING | — |

No approval was recorded.

## J. Future finance and ticket checks

Use this only after a verified source actually contains rows. Do not fill it with synthetic counts.

- Record counts against the frozen snapshot.
- Field mapping for quotes, invoice lines, payment lines, expenses, tickets, comments, and assignment history.
- Completeness of required columns.
- Foreign keys and tenant ids.
- Duplicate primary keys.
- Monetary totals where the source has amounts.
- Ticket history order.
- Permission checks as the runtime role.
- Audit rows for create and update.

Current result for every line: NOT TESTED, because the source count is zero.

## K. File migration checklist

**NO FILE MIGRATION HAS BEEN PERFORMED.**

Before any later file rehearsal: new inventory, file count, total bytes, metadata, owner, tenant, permissions, versions, link integrity, duplicate handling, checksums, upload check, download check, recovery, and rollback. Eligible count today is 0.

## What changed in the application

`app/api/v1/auth.py` now refuses impersonation when the target tenant differs from the administrator's tenant, writes the administrator id into the audit row, and refuses to stop impersonation unless the original user is still an active Admin. No schema change. No database was migrated. The readiness package was not added to the product UI. The application has no cutover-readiness screen, and putting this security package into the general admin UI would expose it to the wrong audience.

## Tests

| Test | Result |
|---|---|
| Admin impersonation flow | PASS |
| Full suite, frontend build, HTTP cross-tenant upload/delete, production restore, cutover login | NOT TESTED |

Phase 12 prepares a readiness and approval package only.

**It does not authorize, execute, or constitute a production cutover.**

No file migration has been performed.

No Finance or ticket data migration has been performed.

Production cutover remains subject to written authorization, verified safeguards, completed prerequisites, and an explicit human Go/No-Go decision.
