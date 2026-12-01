# R1 Platform deploy runbook

## Defaults
- Development and test (`PROTRACK_ENV` of `development`, `dev`, `local`, `test`, or `testing`) may use SQLite. The default URL is `sqlite:///./protrack.db`. On SQLite, application startup runs `create_all` and the phase schema-sync steps.
- Production, staging, and any other `PROTRACK_ENV` refuse to start unless `DATABASE_URL` is PostgreSQL and uses the application role. Those processes do not run startup schema sync. The schema must already be at Alembic head `006_operational_evidence`, applied with the migration role before the API starts.
- `deploy/docker-compose.yml` is a local development stack. It sets `PROTRACK_ENV=development` and `INTERNAL_RELEASE=true`. It is not a production configuration.

## Upload volume
Set `PROTRACK_UPLOAD_DIR` to a persistent path (e.g. `/var/lib/protrack/uploads`).  
If not writable, API starts but `/health` reports `degraded` and logs a warning.

## Greenfield Postgres
1. Start Postgres (see `docker-compose.yml` for a local development database only).
2. `alembic upgrade head` with `PROTRACK_MIGRATION_DATABASE_URL` as the migration role. Head is `006_operational_evidence`. These revisions refuse SQLite and refuse downgrade.
3. Start the API as the application role. PostgreSQL startup checks `alembic_version` and does not create or alter tables. It still runs seeds, due-date sweeps, quote reminders, and the ticket SLA sweep.
4. Optional: `python -m app.jobs.runner --loop` for durable job processing.

## Backups
- SQLite: Admin Backup copies `*.db` files under `Backups/`.
- Postgres: Admin Backup runs `pg_dump -Fc` to `Backups/*.dump` (requires `pg_dump` on PATH).

## Jobs
- Ops maintenance action `process_background_jobs`, or CLI runner above.
- Historical / timesheet imports enqueue durable rows then run via BackgroundTasks.

## Later cutover (not R1 mandatory)
Documented in [ADR-001](../architecture/ADR-001-r1-platform.md). Plan a maintenance window, `pg_dump`/`restore` or ETL, dual validation, then flip `DATABASE_URL`.
