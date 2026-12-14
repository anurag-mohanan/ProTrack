# ProTrack Gate 35 — PostgreSQL Readiness

**PostgreSQL execution: NOT VERIFIED**

**Readiness recommendation: NOT READY for production deployment**

SQLite regression passed. That result does not establish PostgreSQL compatibility. Loopback ports 5432 and 54329 were closed, and no local `psql` or `docker` command was available. No production host was contacted. No migration was created or applied.

## 1. Database architecture

Runtime configuration is `DATABASE_URL` in `app/db/session.py`. The default is `sqlite:///./protrack.db`. SQLite sets `check_same_thread`. Other dialects set `pool_pre_ping`.

Application schema for SQLite is created by `Base.metadata.create_all` during startup and by the `app/db/phase*_schema_sync.py` functions called from `app/main.py`. Those sync functions alter existing tables in place. Several of them branch on dialect: SQLite uses `sqlite_master` and `PRAGMA table_info`; PostgreSQL uses `ADD COLUMN IF NOT EXISTS`.

Alembic is a separate PostgreSQL chain. It is not what the SQLite tests apply.

Customer directory columns (`linkedin_url`, `industry`, `customer_since`, contact LinkedIn) are added by `app/db/phase122_customer_directory_schema_sync.py`. Opportunity tables are created by `app/db/phase121_sales_opportunity_schema_sync.py`, which is untracked and is imported by `app/main.py`. A checkout of HEAD `1894745` fails before startup, so that sync does not run until the file is present.

JSON-shaped fields on several models are stored as text. Dates use SQL `DATE` / `DateTime`. Booleans are SQLAlchemy `Boolean`. Tenant rows use `tenant_id`. Case-insensitive directory search uses SQLAlchemy `ilike`, which PostgreSQL supports and which SQLite tests only approximate.

`schema_sync.py` turns SQLite `PRAGMA foreign_keys` off during some rebuilds and back on afterward. The passing suite therefore does not prove that PostgreSQL will enforce every foreign key.

## 2. Migration chain

Linear head: `006_operational_evidence`.

| Revision | Revises | Role | Downgrade |
| --- | --- | --- | --- |
| `001_r1_baseline` | none | PostgreSQL only. `import_all_models()` then `create_all`. Installs RLS. Does not load an existing database. | Refused. The comment says an earlier downgrade dropped every table. |
| `002_auth_lookup` | `001` | Auth lookup functions owned by the migration role. | Refused. |
| `003_tenant_bind` | `002` | Tenant bind functions and RLS. | Refused. |
| `004_restrict_bind` | `003` | Application role cannot choose a tenant by UUID. | Refused. |
| `005_cutover_review` | `004` | Cutover review tables via `create_all` for those tables only. | Refused. |
| `006_operational_evidence` | `005` | Evidence tables via `create_all` for those tables only. | Refused. |

Every revision raises `RuntimeError` unless the bind dialect is PostgreSQL.

A fresh empty PostgreSQL database can be built only by running this chain, and only when every model module import succeeds. Today that import fails on a clean commit because `sales_opportunities` is absent. After the proposed manifest is present, `001` would create whatever tables `import_all_models()` can see at that moment, including opportunity tables if `app/models/sales_opportunity.py` is on disk.

The chain does not incrementally add customer-directory columns, finance columns, project columns, or timesheet columns onto an older PostgreSQL database. Revisions `002`–`006` do not `ALTER` those business tables. An existing installation is not upgraded to the current models by Alembic. Startup schema sync is the only in-app path that adds later columns, and it was not executed against PostgreSQL.

No revision in this chain contains a data `DELETE` or `DROP TABLE` of business data. Downgrade is intentionally non-reversible so that a downgrade cannot drop the schema. Restore from backup is the documented reverse path, and that restore was not rehearsed.

## 3. PostgreSQL compatibility findings

Not executed:

- Alembic upgrade on an empty PostgreSQL database.
- Alembic upgrade on a copy of an existing database.
- `tests/test_pg_rls_runtime.py`, `test_pg_rls_matrix.py`, `test_pg_rls_coverage.py`, `test_pg_tenant_context.py`, `test_pg_phase4_workflow.py`, and `test_sqlite_pg_loader.py`. They skip unless `PROTRACK_PHASE4=migrate-lab` and a loopback lab URL are set. This gate left `PROTRACK_PHASE4` unset.
- Row-level security, pooled tenant context, and the application-role grant path.

Code-level observations that still need a PostgreSQL run:

- `phase121` uses `UUID` on PostgreSQL and `CHAR(36)` on SQLite for the added activity column.
- `phase122` uses the same `VARCHAR` / `DATE` strings on both dialects.
- `ilike` customer search is valid PostgreSQL syntax. SQLite tests do not prove index or collation behavior.
- SQLite accepts the schema sync `ALTER TABLE` style. PostgreSQL will reject the SQLite branch if a sync function forgets the non-SQLite branch. The sales and customer syncs reviewed here have both branches. This gate did not audit every phase file on a live server.
- `001` `create_all` will not add columns that were introduced only as `ALTER` in a sync function and never added to the model. The directory columns are on the models and also in `phase122`, so a fresh `create_all` and an altered existing table can both end with those columns. An existing PostgreSQL database that never runs the sync will not.

## 4. Foreign-key and constraint gaps

| Relationship | Model constraint | Gap |
| --- | --- | --- |
| `contacts.customer_id` | `ForeignKey("customers.id", ondelete="CASCADE")` | Present on the directory person table. |
| `sales_contacts.customer_id` | `ForeignKey("customers.id", ondelete="CASCADE")` | A second person table. The directory UI does not write it. |
| `sales_opportunities.primary_contact_id` | `ForeignKey("sales_contacts.id")` | Does not reference `contacts.id`. No `ondelete`. |
| `sales_opportunities.customer_id` | `ForeignKey("customers.id")` | No `ondelete` action. |
| `sales_opportunities.project_id` | `ForeignKey("projects.id")`, unique | No `ondelete`. |
| `sales_opportunity_events.opportunity_id` | `ondelete="CASCADE"` | Present on the model. A fresh `create_all` can create it. An `ALTER` path does not. |
| `sales_account_activities.opportunity_id` | Model foreign key to `sales_opportunities.id` | `phase121` adds the column only. No foreign key is added by that `ALTER`. |
| `projects.customer_id` | `ForeignKey("customers.id")`, not nullable | Present. No `ondelete` in the mapped column read for this gate. |
| Timesheet entries | `ondelete="CASCADE"` from the timesheet | Present on the model. |

SQLite does not prove these constraints. PostgreSQL `create_all` would create the model foreign keys for new tables. It would not repair a column that was added later by `ALTER TABLE ... ADD COLUMN` without a constraint.

## 5. Data integrity risks

- Directory duplicate names are rejected in application code for `customers`. That is not a database unique constraint review, and it was not checked on PostgreSQL.
- Two contact tables can diverge. Editing a directory contact does not update `sales_contacts`.
- Opportunity ids stored by the phase 121 column add are not database-enforced until a constraint exists.
- Tenant isolation on PostgreSQL depends on RLS from revisions `001`–`006` and on `PROTRACK_ENABLE_PG_RLS` at runtime. The SQLite suite does not enable that path.
- Finance unconverted quotes are omitted from totals in the SQLite suite, including the restored regression test that is still an uncommitted change. Currency conversion against live rates was disabled with `PROTRACK_FX_LIVE=0`.
- Historical rows were not read from production and were not deleted.

## 6. Backup and restore requirements

Before any production cutover:

- Take a full backup of the production database with a tool that matches the engine actually in production. This gate did not identify that engine by connecting to it.
- Restore that backup onto a disposable server and run the application there.
- Confirm Alembic revision `006_operational_evidence` and the startup schema sync both complete.
- Confirm customer, contact, project, timesheet, finance, and user row counts before and after.
- Keep the backup. Downgrade is refused, so rollback is restore, not `alembic downgrade`.

None of those steps were performed.

## 7. Required remediation

1. Put the proposed source manifest in a commit so a checkout can import `app.main`. This gate must not do that commit.
2. Run a disposable PostgreSQL lab: empty upgrade through `006`, plus the skipped RLS and loader tests with `PROTRACK_PHASE4=migrate-lab` only on loopback. Do not point that flag at production.
3. Compare `Base.metadata` with the lab database and add reviewed migrations for any column that startup sync would add outside Alembic, including the opportunity foreign key missing from the `ALTER`.
4. Decide whether `contacts` or `sales_contacts` is the sales person record before relying on opportunity contact links.
5. Rehearse backup and restore.
6. Set `PROTRACK_SECRET_KEY`, `PROTRACK_ENCRYPTION_KEY`, and an application-role PostgreSQL URL. Do not boot production with `INTERNAL_RELEASE=true` or with the SQLite default URL. `tests/test_production_security.py` already refuses those conditions and passed in the SQLite suite without opening `protrack.db`.

## 8. Recommendation

Do not approve production deployment from this gate.

The application regression on SQLite is strong: 1573 passed, 0 failed. The database architecture is not ready until a disposable PostgreSQL server has created the schema from the real migration chain, the uncommitted sales modules are in the source that migration imports, and a backup restore has been rehearsed.
