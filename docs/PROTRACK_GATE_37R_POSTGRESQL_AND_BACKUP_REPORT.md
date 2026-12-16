# Gate 37R PostgreSQL and backup

PostgreSQL validation: **BLOCKED**.

PostgreSQL backup and restore: **BLOCKED**.

The Gate 37 SQLite rehearsal remains a separate result. It does not show that a PostgreSQL backup can be restored.

## What was available

- `127.0.0.1:5432`: closed.
- `127.0.0.1:54329`: closed. This is the port in `tests/pg_phase4_support.py`.
- `psql`: not on PATH.
- `docker`: not on PATH.
- No software was installed. No database was created. `PROTRACK_PHASE4` was not set. Production was not contacted.

## What an authorized lab needs

1. PostgreSQL on `127.0.0.1` only. The existing lab helper uses port `54329`. The driver in `requirements.txt` is `psycopg2-binary` 2.9.
2. No extension is created by Alembic revisions `001` through `006`. Row-level security is applied in `001_r1_baseline`.
3. `001_r1_baseline` refuses every dialect except PostgreSQL. It runs `create_all` and RLS on a new database. It does not upgrade an existing production schema. Downgrade is refused because an earlier downgrade dropped every table.
4. The helper accepts the flag `PROTRACK_PHASE4=migrate-lab` only, and only for loopback databases named `protrack_phase4` or `protrack_test`. `protrack_empty` is protected.
5. The helper expects bootstrap, migrator, and application roles. A migrator must be allowed to create the database and schema. The application role needs connect and the runtime grants from revision `001`.
6. Test data must be synthetic. Do not load a customer backup into this lab.

## Checks that remain unrun

Fresh database creation, the Alembic chain, model-to-schema comparison, customer and contact relationships, opportunity relationships, projects and timesheets, finance writes, transaction rollback, application startup on PostgreSQL, API smoke tests, `pg_dump`, and restore into a second empty database.

## SQLite rehearsal, unchanged

Gate 37 copied one disposable SQLite file, matched 1 customer, 9 projects, 10 timesheets, 10 entries, and 1 quote, and received HTTP 200 from an API pointed at the restored file. That result stays PASS for SQLite only.
