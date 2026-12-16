# Gate 37 PostgreSQL validation

Status: **BLOCKED**.

SQLite results in the other Gate 37 reports are not evidence that PostgreSQL is ready.

## What was checked

- TCP `127.0.0.1:5432`: closed.
- TCP `127.0.0.1:54329`: closed. This is the port named by `tests/pg_phase4_support.py`.
- `psql`: not on PATH.
- `docker`: not on PATH.
- `PROTRACK_PHASE4` was not set. The lab helper refuses every value except `migrate-lab`, and this gate did not set that flag.

No server was installed. No database was created. No Alembic command was run. No production host was contacted.

## Why a server was not provisioned

Installing PostgreSQL, starting Docker, or opening a non-loopback database would change the machine or risk a shared server. This gate does not authorize that.

## Environment required before this workstream can run

All of the following, on loopback only:

1. PostgreSQL listening on `127.0.0.1`. The existing lab helper expects port `54329`.
2. A bootstrap role that can create a database, and application and migrator roles. The helper’s default database name is `protrack_phase4`. `protrack_empty` is protected and must not be used.
3. The process environment `PROTRACK_PHASE4=migrate-lab` for that process only. Any other value is refused before a connection.
4. An empty lab database. Do not point the URL at production or at `192.168.20.254`.
5. `psql` or an equivalent client if a manual restore rehearsal is added later.

With that lab, the unfinished checks are: Alembic upgrade on a fresh database, model-to-schema comparison, customer and contact relationships, project and timesheet writes, a finance quote, indexes and constraints, rollback of a failed transaction, and the PostgreSQL tests that currently skip.

## Result

Fresh creation, upgrade, schema comparison, and PostgreSQL integration tests: **NOT VERIFIED**.
