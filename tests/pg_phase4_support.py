"""Create the Phase 4 database without touching protrack_empty or dropping anything."""

from __future__ import annotations

import os
import subprocess
import sys

from sqlalchemy import create_engine, text

DATABASE = "protrack_phase4"
BOOTSTRAP = os.getenv(
    "PROTRACK_BOOTSTRAP_URL",
    "postgresql+psycopg2://protrack_bootstrap:protrack_bootstrap_dev@127.0.0.1:54329/postgres",
)
APP_URL = (
    f"postgresql+psycopg2://protrack_app:protrack_app_dev@127.0.0.1:54329/{DATABASE}"
)
MIGRATOR_URL = (
    f"postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/{DATABASE}"
)
PROTECTED = frozenset({"protrack_empty", "postgres", "template0", "template1", DATABASE})


def ensure_phase4_database() -> str:
    if DATABASE in {"protrack_empty", "postgres", "template0", "template1"}:
        raise RuntimeError(DATABASE)
    admin = create_engine(BOOTSTRAP, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": DATABASE},
        ).scalar()
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{DATABASE}" OWNER protrack_migrator'))
    admin.dispose()
    owner = create_engine(BOOTSTRAP.replace("/postgres", f"/{DATABASE}"), isolation_level="AUTOCOMMIT")
    with owner.connect() as connection:
        connection.execute(text("ALTER SCHEMA public OWNER TO protrack_migrator"))
        connection.execute(text(f"GRANT CONNECT ON DATABASE {DATABASE} TO protrack_app"))
        connection.execute(text(f"GRANT CONNECT ON DATABASE {DATABASE} TO protrack_migrator"))
    owner.dispose()
    completed = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=os.getcwd(),
        env={
            **os.environ,
            "DATABASE_URL": MIGRATOR_URL,
            "PROTRACK_APP_ROLE": "protrack_app",
        },
        capture_output=True,
        text=True,
        timeout=180,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stdout + "\n" + completed.stderr)
    os.environ.pop("DATABASE_URL", None)
    return APP_URL
