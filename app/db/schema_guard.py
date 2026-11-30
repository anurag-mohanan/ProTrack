"""Refuse to invent a PostgreSQL schema at application startup.

SQLite development and the existing test suite still use ``create_all`` and the
phase sync scripts. PostgreSQL must already be at the Alembic head. Startup
does not create tables, alter columns, or stamp a database that was never migrated.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

ALEMBIC_HEAD = "006_operational_evidence"


def uses_startup_schema_sync(engine: Engine) -> bool:
    """True only for SQLite, where phase sync is still the compatibility path."""
    return engine.dialect.name == "sqlite"


def assert_postgres_schema_ready(engine: Engine) -> None:
    """Raise when PostgreSQL is not exactly at the reviewed Alembic head.

    A missing ``alembic_version`` table is a failure. This function does not
    create that table and does not stamp the database.
    """
    if engine.dialect.name != "postgresql":
        return
    try:
        with engine.connect() as connection:
            version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    except Exception as exc:
        raise RuntimeError(
            "PostgreSQL schema is not managed by Alembic. "
            "Run `alembic upgrade head` with PROTRACK_MIGRATION_DATABASE_URL "
            "as the migration role, then start the API as the application role. "
            "Startup will not create or alter tables."
        ) from exc
    if version != ALEMBIC_HEAD:
        raise RuntimeError(
            "PostgreSQL schema version "
            f"{version!r} is not the Alembic head {ALEMBIC_HEAD!r}. "
            "Apply migrations with the migration role. "
            "Startup will not repair the schema."
        )
