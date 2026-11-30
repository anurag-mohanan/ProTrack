"""Create protrack_phase10 if it is missing. Does not drop or overwrite."""

from __future__ import annotations

import os
import subprocess
import sys

from sqlalchemy import create_engine, text

HOST = "127.0.0.1"
PORT = 54329
DATABASE = "protrack_phase10"
BOOTSTRAP = (
    f"postgresql+psycopg2://protrack_bootstrap:protrack_bootstrap_dev@{HOST}:{PORT}/postgres"
)
MIGRATOR = (
    f"postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@{HOST}:{PORT}/{DATABASE}"
)
FORBIDDEN = {
    "postgres",
    "template0",
    "template1",
    "protrack_empty",
    "protrack_auth_synth",
    "protrack_phase4",
    "protrack_rehearsal",
    "protrack_phase9",
    "protrack_phase9_restore",
    "protrack_loader_fk4",
    "protrack_loader_synth",
    "protrack_loader_uuid",
    "protrack_loader_uuid2",
}


def main() -> None:
    if DATABASE in FORBIDDEN:
        raise SystemExit(DATABASE)
    admin = create_engine(BOOTSTRAP, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        identity = connection.execute(
            text("SELECT current_database(), current_user, inet_server_port()")
        ).one()
        if identity[0] != "postgres" or int(identity[2]) != PORT:
            raise SystemExit("admin connection is not the local lab")
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": DATABASE},
        ).scalar()
        if exists:
            raise SystemExit(f"{DATABASE} already exists; refusing to overwrite")
        connection.execute(text(f'CREATE DATABASE "{DATABASE}" OWNER protrack_migrator'))
    admin.dispose()
    owner = create_engine(
        BOOTSTRAP.replace("/postgres", f"/{DATABASE}"),
        isolation_level="AUTOCOMMIT",
    )
    with owner.connect() as connection:
        connection.execute(text("ALTER SCHEMA public OWNER TO protrack_migrator"))
        connection.execute(text(f"GRANT CONNECT ON DATABASE {DATABASE} TO protrack_app"))
        connection.execute(text(f"GRANT CONNECT ON DATABASE {DATABASE} TO protrack_migrator"))
    owner.dispose()
    completed = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=os.getcwd(),
        env={**os.environ, "DATABASE_URL": MIGRATOR, "PROTRACK_APP_ROLE": "protrack_app"},
        text=True,
        capture_output=True,
        timeout=180,
    )
    if completed.returncode != 0:
        print(completed.stdout)
        print(completed.stderr)
        raise SystemExit(f"upgrade failed for {DATABASE}")
    print("PREPARED", DATABASE)


if __name__ == "__main__":
    main()
