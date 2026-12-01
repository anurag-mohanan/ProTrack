"""Synthetic tests for the SQLite loader. They never open protrack.db or protrack_empty."""

from __future__ import annotations

import os
import sqlite3
import uuid
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from app.migration.sqlite_to_pg.loader import migrate
from app.migration.sqlite_to_pg.reconcile import reconcile
from app.migration.sqlite_to_pg.source import assert_source_is_copy, connect_readonly
from tests.pg_phase4_support import assert_lab_target

BOOTSTRAP = os.getenv(
    "PROTRACK_BOOTSTRAP_URL",
    "postgresql+psycopg2://protrack_bootstrap:protrack_bootstrap_dev@127.0.0.1:54329/postgres",
)
MIGRATOR = "postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/{database}"

pytestmark = pytest.mark.skipif(
    not os.getenv("PROTRACK_RUN_PG_LOADER"),
    reason="PROTRACK_RUN_PG_LOADER is not set",
)


def _admin():
    assert_lab_target(BOOTSTRAP)
    engine = create_engine(BOOTSTRAP, isolation_level="AUTOCOMMIT")
    return engine


def _create_database(name: str) -> str:
    admin = _admin()
    with admin.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": name},
        ).scalar()
        if name in {"protrack_empty", "postgres"}:
            raise AssertionError(name)
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{name}" OWNER protrack_migrator'))
    admin.dispose()
    admin_db = create_engine(
        BOOTSTRAP.replace("/postgres", f"/{name}"),
        isolation_level="AUTOCOMMIT",
    )
    with admin_db.connect() as connection:
        connection.execute(text("ALTER SCHEMA public OWNER TO protrack_migrator"))
        connection.execute(text("GRANT CONNECT ON DATABASE " + name + " TO protrack_app"))
    admin_db.dispose()
    url = MIGRATOR.format(database=name)
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE IF NOT EXISTS customers (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, name text NOT NULL, balance numeric)"))
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS contacts (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, "
                "customer_id uuid REFERENCES customers(id), name text, note text)"
            )
        )
    engine.dispose()
    return url


def _sqlite(path: Path, *, balance: str = "10.50") -> None:
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE customers (id text PRIMARY KEY, tenant_id text NOT NULL, name text NOT NULL, balance numeric)")
    connection.execute("CREATE TABLE contacts (id text PRIMARY KEY, tenant_id text NOT NULL, customer_id text REFERENCES customers(id), name text, note text)")
    tenant_a = "00000000000040008000000000000001"
    tenant_b = "00000000-0000-4000-8000-0000000000b1"
    customer_a = str(uuid.uuid4())
    customer_b = str(uuid.uuid4())
    connection.execute(
        "INSERT INTO customers VALUES (?, ?, ?, ?)",
        (customer_a, tenant_a, "Alpha", balance),
    )
    connection.execute(
        "INSERT INTO customers VALUES (?, ?, ?, ?)",
        (customer_b, tenant_b, "Beta", None),
    )
    connection.execute(
        "INSERT INTO contacts VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), tenant_a, customer_a, "Ada", None),
    )
    connection.commit()
    connection.close()


def test_original_database_is_refused(tmp_path: Path):
    original = Path.cwd() / "protrack.db"
    if original.exists():
        with pytest.raises(RuntimeError, match="original"):
            assert_source_is_copy(original)
    source = tmp_path / "sample.db"
    sqlite3.connect(source).close()
    assert assert_source_is_copy(source) == source.resolve()


def test_readonly_connection_rejects_writes(tmp_path: Path):
    source = tmp_path / "sample.db"
    _sqlite(source)
    connection = connect_readonly(source)
    try:
        with pytest.raises(sqlite3.OperationalError):
            connection.execute("CREATE TABLE blocked (id integer)")
    finally:
        connection.close()


def test_refuses_validation_database(tmp_path: Path):
    source = tmp_path / "sample.db"
    _sqlite(source)
    url = "postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/protrack_empty"
    with pytest.raises(RuntimeError, match="protrack_empty"):
        migrate(source=source, target_url=url, port=54329)


def test_synthetic_load_preserves_tenants_amounts_and_is_idempotent(tmp_path: Path):
    source = tmp_path / "sample.db"
    _sqlite(source, balance="1234.56")
    url = _create_database("protrack_loader_uuid2")
    first = migrate(source=source, target_url=url, port=54329)
    assert first["overall"] == "PASS"
    assert first["failed_records"] == 0
    engine = create_engine(url)
    sqlite_connection = connect_readonly(source)
    try:
        with engine.connect() as connection:
            report = reconcile(sqlite_connection, connection)
            amount = connection.execute(text("SELECT balance FROM customers WHERE name = 'Alpha'")).scalar()
            tenants = connection.execute(text("SELECT COUNT(DISTINCT tenant_id) FROM customers")).scalar()
            prosohm = connection.execute(
                text(
                    "SELECT COUNT(*) FROM customers "
                    "WHERE tenant_id = '00000000-0000-4000-8000-000000000001'"
                )
            ).scalar()
    finally:
        sqlite_connection.close()
        engine.dispose()
    assert report["overall"] == "PASS", report
    assert Decimal(str(amount)) == Decimal("1234.56")
    assert tenants == 2
    assert prosohm == 1
    second = migrate(source=source, target_url=url, port=54329)
    assert second["overall"] == "PASS"
    assert second["migrated_records"] == 0
    assert second["skipped_records"] >= 3


def test_orphan_check_uses_the_real_parent_key(tmp_path: Path):
    source = tmp_path / "sample.db"
    connection = sqlite3.connect(source)
    connection.execute("CREATE TABLE parents (code text PRIMARY KEY, tenant_id text NOT NULL)")
    connection.execute(
        "CREATE TABLE children (id text PRIMARY KEY, tenant_id text NOT NULL, parent_code text, "
        "FOREIGN KEY (parent_code) REFERENCES parents(code))"
    )
    connection.execute(
        "INSERT INTO parents VALUES ('P1', '00000000-0000-4000-8000-0000000000a1')"
    )
    connection.execute(
        "INSERT INTO children VALUES ('c1', '00000000-0000-4000-8000-0000000000a1', 'MISSING')"
    )
    connection.commit()
    connection.close()
    url = _create_database("protrack_loader_fk4")
    engine = create_engine(url)
    with engine.begin() as pg:
        pg.execute(text("CREATE TABLE IF NOT EXISTS parents (code text PRIMARY KEY, tenant_id uuid NOT NULL)"))
        pg.execute(
            text(
                "CREATE TABLE IF NOT EXISTS children (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, parent_code text)"
            )
        )
        pg.execute(
            text(
                "INSERT INTO parents VALUES ('P1', '00000000-0000-4000-8000-0000000000a1') "
                "ON CONFLICT (code) DO NOTHING"
            )
        )
        pg.execute(
            text(
                "INSERT INTO children VALUES "
                "('00000000-0000-4000-8000-0000000000c1', "
                "'00000000-0000-4000-8000-0000000000b1', 'P1') "
                "ON CONFLICT (id) DO NOTHING"
            )
        )
        pg.execute(
            text(
                "INSERT INTO children VALUES "
                "('00000000-0000-4000-8000-0000000000c2', "
                "'00000000-0000-4000-8000-0000000000a1', 'GONE') "
                "ON CONFLICT (id) DO NOTHING"
            )
        )
        exists = pg.execute(
            text("SELECT 1 FROM pg_constraint WHERE conname = 'children_parent_fk'")
        ).scalar()
        if not exists:
            pg.execute(
                text(
                    "ALTER TABLE children ADD CONSTRAINT children_parent_fk "
                    "FOREIGN KEY (parent_code) REFERENCES parents(code) NOT VALID"
                )
            )
    sqlite_connection = connect_readonly(source)
    engine = create_engine(url)
    with engine.connect() as pg:
        report = reconcile(sqlite_connection, pg)
    sqlite_connection.close()
    engine.dispose()
    assert report["foreign_keys_not_validated"] == []
    assert any(item["child"] == "children" and item["orphans"] == 1 for item in report["foreign_key_orphans"])
    assert any(item["child"] == "children" for item in report["cross_tenant_relationships"])
    assert report["overall"] == "FAIL"
