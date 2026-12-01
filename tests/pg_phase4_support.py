"""Create the Phase 4 database without touching protrack_empty or dropping anything.

Connecting and migrating require the exact opt-in ``PROTRACK_PHASE4=migrate-lab``.
Any other value, including a value inherited from a developer shell, is refused
before a connection is opened.
"""

from __future__ import annotations

import os
import subprocess
import sys
from urllib.parse import urlparse

from sqlalchemy import create_engine, text

DATABASE = "protrack_phase4"
LAB_OPT_IN = "migrate-lab"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})
ALLOWED_LAB_DATABASES = frozenset({"protrack_phase4", "protrack_test"})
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


def lab_migration_opted_in() -> bool:
    """True only for an explicit lab migration request, not a leftover shell flag."""
    return os.getenv("PROTRACK_PHASE4", "").strip() == LAB_OPT_IN


def assert_lab_target(url: str, *, allowed_databases: frozenset[str] | None = None) -> None:
    """Reject a non-loopback host, and a database name outside the allowlist when one is given.

    The URL is not included in the error.
    """
    normalized = url.replace("postgresql+psycopg2://", "postgresql://", 1)
    parsed = urlparse(normalized)
    if parsed.hostname not in LOOPBACK_HOSTS:
        raise RuntimeError("Refusing a non-loopback database host.")
    if allowed_databases is not None:
        name = (parsed.path or "").lstrip("/").split("?")[0]
        if name not in allowed_databases:
            raise RuntimeError("Refusing a database name outside the lab allowlist.")


def ensure_phase4_database() -> str:
    if not lab_migration_opted_in():
        raise RuntimeError(
            "Refusing to connect to or migrate the Phase 4 lab. "
            "Set PROTRACK_PHASE4=migrate-lab in this process only."
        )
    assert_lab_target(BOOTSTRAP)
    assert_lab_target(APP_URL, allowed_databases=frozenset({DATABASE}))
    assert_lab_target(MIGRATOR_URL, allowed_databases=frozenset({DATABASE}))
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
    return APP_URL
