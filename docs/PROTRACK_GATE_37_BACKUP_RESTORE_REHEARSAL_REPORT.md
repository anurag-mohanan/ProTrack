# Gate 37 backup and restore rehearsal

Status: **PASS** for one disposable SQLite database. **NOT VERIFIED** for PostgreSQL. This does not close the operational backup blocker.

## Source

- File: `C:\Users\anumoh\AppData\Local\Temp\protrack_gate37_hours.db`
- Engine: SQLite, created by `Base.metadata.create_all` in a disposable process.
- Data: 1 synthetic customer, 9 projects, 10 timesheets, 10 entries, 1 currency (`XXX`), 1 quote linked to a project.
- No production file was opened.

## Backup

Command: Python `sqlite3.Connection.backup` from the source file to `C:\Users\anumoh\AppData\Local\Temp\protrack_gate37_restore.db`.

The rehearsal script that created the data and the backup finished in 9.0 seconds. The backup file size was 4,796,416 bytes. That duration includes schema creation and the hour cases, not only the copy.

## Integrity

| Table | Source | Restored |
| --- | --- | --- |
| customers | 1 | 1 |
| projects | 9 | 9 |
| timesheets | 10 | 10 |
| timesheet_entries | 10 | 10 |
| quotes | 1 | 1 |
| currencies | 1 | 1 |
| projects without a customer | 0 | 0 |
| quotes whose project is missing | 0 | 0 |

## Startup

Uvicorn was started with `DATABASE_URL` pointed at the restored file, on `127.0.0.1:8106`.

- `GET /health` returned 200.
- After startup, the same six counts were unchanged.

## Limitations

- This is a file copy of SQLite, not `pg_dump` or a point-in-time PostgreSQL restore.
- The source was created by model `create_all`, not by the Alembic chain.
- Startup warnings about unset secret and encryption keys were the usual disposable-server warnings. They were not printed here.
- No second application process wrote data during the backup, so concurrency was not tested.
