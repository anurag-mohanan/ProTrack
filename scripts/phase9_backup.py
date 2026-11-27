"""Backup protrack_phase9 and restore it into a new database. Does not drop anything."""

from __future__ import annotations

import hashlib
import os
import subprocess
import time
from pathlib import Path

from sqlalchemy import create_engine, text

HOST = "127.0.0.1"
PORT = "54329"
SOURCE = "protrack_phase9"
RESTORE = "protrack_phase9_restore"
DUMP = Path.home() / "AppData" / "Local" / "protrack-pg" / "rehearsal" / "protrack-phase9.dump"
PG_DUMP = Path.home() / "AppData" / "Local" / "protrack-pg" / "pgsql" / "bin" / "pg_dump.exe"
PG_RESTORE = Path.home() / "AppData" / "Local" / "protrack-pg" / "pgsql" / "bin" / "pg_restore.exe"
BOOTSTRAP = f"postgresql+psycopg2://protrack_bootstrap:protrack_bootstrap_dev@{HOST}:{PORT}/postgres"
MIGRATOR_SOURCE = (
    f"postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@{HOST}:{PORT}/{SOURCE}"
)
MIGRATOR_RESTORE = (
    f"postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@{HOST}:{PORT}/{RESTORE}"
)
FORBIDDEN = {
    "postgres",
    "protrack_empty",
    "protrack_phase4",
    "protrack_rehearsal",
    "protrack_phase9",
    "protrack.db",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def counts(url: str) -> dict[str, int]:
    engine = create_engine(url)
    with engine.connect() as connection:
        who = connection.execute(
            text("SELECT current_database(), current_user, inet_server_port()")
        ).one()
        if who[0] not in {SOURCE, RESTORE} or int(who[2]) != int(PORT):
            raise SystemExit(f"unexpected database {who}")
        values = {}
        for table in (
            "projects",
            "customers",
            "milestones",
            "timesheets",
            "quotes",
            "tickets",
            "users",
        ):
            values[table] = int(connection.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar() or 0)
    engine.dispose()
    return values


def main() -> None:
    if RESTORE in FORBIDDEN or SOURCE in {"postgres", "protrack_empty", "protrack_rehearsal"}:
        raise SystemExit("refusing database")
    env = {**os.environ, "PGPASSWORD": "protrack_migrator_dev"}
    started = time.perf_counter()
    dump = subprocess.run(
        [
            str(PG_DUMP),
            "-h",
            HOST,
            "-p",
            PORT,
            "-U",
            "protrack_migrator",
            "-d",
            SOURCE,
            "-Fc",
            "-f",
            str(DUMP),
        ],
        env=env,
        text=True,
        capture_output=True,
        timeout=180,
    )
    dump_seconds = time.perf_counter() - started
    if dump.returncode != 0:
        raise SystemExit(dump.stderr)
    print(f"DUMP bytes={DUMP.stat().st_size} sha256={sha256(DUMP)} seconds={dump_seconds:.1f}")
    admin = create_engine(BOOTSTRAP, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": RESTORE},
        ).scalar()
        if exists:
            raise SystemExit(f"{RESTORE} already exists; refusing to overwrite")
        connection.execute(text(f'CREATE DATABASE "{RESTORE}" OWNER protrack_migrator'))
    admin.dispose()
    started = time.perf_counter()
    restored = subprocess.run(
        [
            str(PG_RESTORE),
            "-h",
            HOST,
            "-p",
            PORT,
            "-U",
            "protrack_migrator",
            "-d",
            RESTORE,
            "--no-owner",
            str(DUMP),
        ],
        env=env,
        text=True,
        capture_output=True,
        timeout=180,
    )
    restore_seconds = time.perf_counter() - started
    if restored.returncode != 0:
        print(restored.stderr)
        raise SystemExit(restored.returncode)
    print(f"RESTORE seconds={restore_seconds:.1f}")
    source_counts = counts(MIGRATOR_SOURCE)
    restore_counts = counts(MIGRATOR_RESTORE)
    print("SOURCE", source_counts)
    print("RESTORED", restore_counts)
    if source_counts != restore_counts:
        raise SystemExit("restore counts differ")


if __name__ == "__main__":
    main()
