# PostgreSQL, Alembic, and row-level security

This is the local development path. It is not a production cutover and it does not read `protrack.db`.

## Roles

| Role | Purpose | Privileges |
| --- | --- | --- |
| `POSTGRES_USER` (`protrack`) | Docker bootstrap only | Superuser. Not used by the API. |
| `protrack_migrator` | `alembic upgrade` | Owns the database. `BYPASSRLS` so migrations can create tables and load rows. Not a superuser. |
| `protrack_app` | API runtime | `SELECT/INSERT/UPDATE/DELETE` on tables. No `BYPASSRLS`. Does not own the tables. Subject to row-level security. |

Local passwords live in `deploy/postgres/init-roles.sql` and `deploy/docker-compose.yml`. They are development values.

## Setup

Docker is required.

```text
docker compose -f deploy/docker-compose.yml up --build
```

The first database start runs `deploy/postgres/init-roles.sql`. The API container then runs `alembic upgrade head` as `protrack_migrator` and starts uvicorn as `protrack_app`.

`001_r1_baseline` creates the ORM schema and installs forced row-level security. `002_auth_lookup` adds the pre-tenant identity functions and the unattributed authentication-event table. Downgrade of either revision raises and does not drop business tables.

## Reset (development volume only)

```text
docker compose -f deploy/docker-compose.yml down -v
```

That deletes the named development volume. It does not touch `protrack.db`.

## What startup does

- SQLite: `create_all` and the existing phase sync scripts still run, so the current test suite and the Prosohm SQLite file keep their upgrade path.
- PostgreSQL: startup checks `alembic_version` and stops if it is missing or not `002_auth_lookup`. It does not create tables and it does not stamp an existing database. A database still at `001_r1_baseline` will not start.

## Existing Prosohm data

Do not run this migration against the live database. A future cutover needs a backup, a restore into a new PostgreSQL database, a schema compatibility check against the ORM metadata, a one-time stamp only after that check passes, row counts per table, and a rollback that restores the backup. Phase sync remains the SQLite upgrade path until that cutover is rehearsed. Tables that exist only as raw SQL outside the models are not created by the baseline.

## Tenant setting

Each PostgreSQL transaction sets `app.current_tenant_id` from the authenticated user or the job's tenant. The setting is transaction-local, so a pooled connection does not keep it after commit or rollback. An empty or invalid value matches no tenant rows. Policies do not contain a bypass switch or the Prosohm tenant id.

The HTTP API does not accept a tenant from the client. `X-Tenant-Id` is rejected when it disagrees with the authenticated user, and the JWT tenant is checked against the user row before the setting is applied.

This stops application bugs that forget a tenant filter, including raw SQL run on the request session. It does not stop code that is allowed to run as `protrack_app`. That role can call `set_config('app.current_tenant_id', ...)` itself. PostgreSQL has no grant that reserves a custom setting for one function. A compromised application process can choose another tenant. Isolation from that process would require a different database role per tenant, which this deployment does not use.

Background jobs walk active tenants and then bind the job's own tenant. They do not scan tenant data with the filter turned off.

## Rehearsal

Phase 6 loaded a snapshot of the local SQLite file into `protrack_rehearsal` on `127.0.0.1:54329`. That database is not the API's default database. The original `protrack.db` was not opened for writing. The four loader fixture databases were left in place and were not dropped.

Nullable foreign keys that form a cycle are inserted empty and then set back to the SQLite value after both tables exist. NOT NULL foreign keys still decide load order. Constraints are not dropped.

## Identity lookup

`protrack_auth_lookup_email`, `protrack_auth_lookup_id`, and `protrack_auth_lookup_subject` are `SECURITY DEFINER`, owned by `protrack_migrator`, with `search_path` fixed to `public`. `protrack_app` may execute them. Each returns only `id` and `tenant_id`, and at most two rows. The login HTTP response stays a generic 401 and does not include the email or the tenant. Direct execution of the function does reveal which tenant an email belongs to. That is a database-level discovery path for anyone who can already run SQL as `protrack_app`, not an HTTP response leak. `auth_security_events` has forced row-level security and an insert-only policy, so the application role cannot read those rows.
