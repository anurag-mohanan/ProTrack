"""Apply revision 005 to lab databases that are exactly at 004.

Does not create, drop, or restore databases. Skips phase 9 evidence databases
and loader databases.
"""

from __future__ import annotations

import os
import subprocess
import sys

from sqlalchemy import create_engine, text

HOST = "127.0.0.1"
PORT = 54329
ADMIN = f"postgresql+psycopg2://protrack_bootstrap:protrack_bootstrap_dev@{HOST}:{PORT}/postgres"
MIG = f"postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@{HOST}:{PORT}/{{name}}"
SKIP = {
    "postgres",
    "template0",
    "template1",
    "protrack_phase9",
    "protrack_phase9_restore",
    "protrack_loader_fk4",
    "protrack_loader_synth",
    "protrack_loader_uuid",
    "protrack_loader_uuid2",
}


def main() -> None:
    engine = create_engine(ADMIN, isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        names = [
            row[0]
            for row in connection.execute(
                text("SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY 1")
            )
        ]
    for name in names:
        if name in SKIP:
            print("SKIP", name)
            continue
        probe = create_engine(MIG.format(name=name))
        try:
            with probe.connect() as connection:
                version = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
        except Exception as exc:
            print("UNREADABLE", name, type(exc).__name__)
            continue
        finally:
            probe.dispose()
        if version != "004_restrict_bind":
            print("LEAVE", name, version)
            continue
        env = os.environ.copy()
        env["DATABASE_URL"] = MIG.format(name=name)
        env.pop("PROTRACK_APP_DATABASE_URL", None)
        completed = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=os.getcwd(),
            env=env,
            text=True,
        )
        if completed.returncode != 0:
            raise SystemExit(f"{name} upgrade failed")
        print("UPGRADED", name)


if __name__ == "__main__":
    main()
