"""Create protrack_phase9 if it does not exist, then migrate it to Alembic head.

Refuses every database that already exists. Does not drop or overwrite.
"""

from __future__ import annotations

import os
import subprocess
import sys

from sqlalchemy import create_engine, text

HOST = "127.0.0.1"
PORT = 54329
DATABASE = "protrack_phase9"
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
        print(f"ADMIN db={identity[0]} role={identity[1]} port={identity[2]}")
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
        who = connection.execute(
            text("SELECT current_database(), current_user, inet_server_port()")
        ).one()
        print(f"TARGET db={who[0]} role={who[1]} port={who[2]}")
    owner.dispose()
    completed = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=os.getcwd(),
        env={**os.environ, "DATABASE_URL": MIGRATOR, "PROTRACK_APP_ROLE": "protrack_app"},
        text=True,
        capture_output=True,
        timeout=180,
    )
    print(completed.stdout)
    print(completed.stderr)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)
    check = create_engine(MIGRATOR)
    with check.connect() as connection:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
        role = connection.execute(
            text(
                "SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            )
        ).one()
        print(f"REVISION {revision} role={role[0]} super={role[1]} bypass={role[2]}")
        if revision != "003_tenant_bind" or role[0] != "protrack_migrator" or role[1]:
            raise SystemExit("target is not the expected rehearsal database")
    check.dispose()


if __name__ == "__main__":
    main()
