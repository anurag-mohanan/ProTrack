"""Load a read-only SQLite copy into an isolated PostgreSQL database.

The loader refuses the original Prosohm file and the validation database
``protrack_empty``. It must run as ``protrack_migrator``. The API role is rejected.
"""

from __future__ import annotations

import logging
import sqlite3
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from app.migration.sqlite_to_pg.errors import failure_record
from app.migration.sqlite_to_pg.inventory import count_rows, sqlite_columns, sqlite_tables
from app.migration.sqlite_to_pg.source import connect_readonly

logger = logging.getLogger("protrack.migration")

FORBIDDEN_DATABASES = frozenset({"protrack_empty", "postgres", "template0", "template1"})
MIGRATION_ROLE = "protrack_migrator"
FINANCIAL_TABLES = frozenset(
    {
        "quotes",
        "quote_invoice_lines",
        "quote_payment_lines",
        "quote_payment_milestones",
        "expenses",
        "budgets",
        "finance_plan_lines",
    }
)


def assert_target(connection: Connection, *, database: str, port: int) -> None:
    row = connection.execute(
        text(
            """
            SELECT current_database() AS database_name,
                   current_user AS user_name,
                   inet_server_port() AS port,
                   r.rolsuper,
                   r.rolbypassrls
            FROM pg_roles r
            WHERE r.rolname = current_user
            """
        )
    ).mappings().one()
    if row["database_name"] != database:
        raise RuntimeError(
            f"Connected to {row['database_name']}, not the requested database {database}."
        )
    if int(row["port"]) != int(port):
        raise RuntimeError(f"Connected to port {row['port']}, not the requested port {port}.")
    if row["database_name"] in FORBIDDEN_DATABASES:
        raise RuntimeError(
            f"Refusing to load {row['database_name']}. "
            "That database is not a migration rehearsal target."
        )
    if row["user_name"] != MIGRATION_ROLE:
        raise RuntimeError(
            f"Loader connected as {row['user_name']}. "
            "Use protrack_migrator for loading only. Do not point the API at this URL."
        )
    if row["rolsuper"]:
        raise RuntimeError("Refusing to load as a PostgreSQL superuser.")


def database_name_from_url(url: str) -> str:
    path = urlparse(url).path.lstrip("/")
    name = path.split("?")[0]
    if not name or name in FORBIDDEN_DATABASES:
        raise RuntimeError(f"Target database {name!r} is not an allowed rehearsal database.")
    return name


def _postgres_tables(connection: Connection) -> dict[str, dict[str, Any]]:
    rows = connection.execute(
        text(
            """
            SELECT table_name, column_name, data_type, udt_name, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position
            """
        )
    ).mappings()
    tables: dict[str, dict[str, Any]] = {}
    for row in rows:
        table = tables.setdefault(row["table_name"], {"columns": {}})
        table["columns"][row["column_name"]] = {
            "data_type": row["data_type"],
            "udt_name": row["udt_name"],
            "nullable": row["is_nullable"] == "YES",
        }
    keys = connection.execute(
        text(
            """
            SELECT tc.table_name, kcu.column_name, kcu.ordinal_position
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
            WHERE tc.table_schema = 'public' AND tc.constraint_type = 'PRIMARY KEY'
            ORDER BY tc.table_name, kcu.ordinal_position
            """
        )
    ).mappings()
    for row in keys:
        tables.setdefault(row["table_name"], {"columns": {}}).setdefault("primary_key", []).append(
            row["column_name"]
        )
    fks = connection.execute(
        text(
            """
            SELECT tc.table_name AS child, ccu.table_name AS parent, kcu.column_name AS column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
              ON ccu.constraint_name = tc.constraint_name AND ccu.table_schema = tc.table_schema
            WHERE tc.table_schema = 'public' AND tc.constraint_type = 'FOREIGN KEY'
            """
        )
    ).mappings()
    edges = []
    for row in fks:
        edges.append((row["child"], row["parent"], row["column_name"]))
        tables.setdefault(row["child"], {"columns": {}}).setdefault("foreign_keys", []).append(
            {"column": row["column_name"], "parent": row["parent"]}
        )
    return tables


def _nullable_foreign_keys(meta: dict[str, Any]) -> list[str]:
    """Nullable foreign keys can be filled after both sides of a cycle exist.

    The value from SQLite is written back in a second pass. Nothing is rewritten
    to a different business value, and NOT NULL foreign keys still control load order.
    """
    primary_key = set(meta.get("primary_key") or [])
    columns = meta.get("columns") or {}
    names: list[str] = []
    for item in meta.get("foreign_keys", []):
        column = item["column"]
        if column in primary_key:
            continue
        if columns.get(column, {}).get("nullable"):
            names.append(column)
    return names


def load_order(table_names: list[str], foreign_keys: list[tuple[str, str, str]]) -> tuple[list[str], list[str]]:
    dependencies = {name: set() for name in table_names}
    for child, parent, _column in foreign_keys:
        if child in dependencies and parent in dependencies and child != parent:
            dependencies[child].add(parent)
    ready = sorted(name for name, deps in dependencies.items() if not deps)
    ordered: list[str] = []
    while ready:
        current = ready.pop(0)
        ordered.append(current)
        for name, deps in dependencies.items():
            if current in deps:
                deps.discard(current)
                if not deps and name not in ordered and name not in ready:
                    ready.append(name)
        ready.sort()
    cyclic = sorted(name for name in table_names if name not in ordered)
    return ordered + cyclic, cyclic


def _adapt(value: Any, data_type: str) -> Any:
    if value is None:
        return None
    kind = data_type.lower()
    if kind == "boolean":
        if isinstance(value, str):
            return value.strip().lower() in {"1", "t", "true", "yes"}
        return bool(value)
    if kind in {"numeric", "decimal"}:
        return Decimal(str(value))
    if kind == "uuid":
        if isinstance(value, memoryview):
            value = value.tobytes()
        if isinstance(value, bytes):
            if len(value) != 16:
                raise ValueError("uuid value must be 16 bytes")
            text_value = value.hex()
        else:
            text_value = str(value).strip()
            if len(text_value) != 32 or "-" in text_value:
                return text_value
        return (
            f"{text_value[0:8]}-{text_value[8:12]}-{text_value[12:16]}-"
            f"{text_value[16:20]}-{text_value[20:32]}"
        )
    if kind == "bytea" and isinstance(value, str):
        return value.encode("utf-8")
    return value


def _target_count(connection: Connection, table: str) -> int:
    return int(connection.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar() or 0)


def _insert_table(
    sqlite_connection: sqlite3.Connection,
    pg: Connection,
    table: str,
    source_columns: list[dict[str, Any]],
    target_columns: dict[str, dict[str, Any]],
    primary_key: list[str],
    self_fk_columns: set[str],
) -> dict[str, Any]:
    shared = [column["name"] for column in source_columns if column["name"] in target_columns]
    if not shared:
        return {"status": "NOT MIGRATED", "source": 0, "migrated": 0, "failed": 0, "skipped": 0, "detail": "no shared columns"}
    source_count = count_rows(sqlite_connection, table)
    before = _target_count(pg, table)
    if before and before == source_count:
        return {
            "status": "PASS",
            "source": source_count,
            "target": before,
            "migrated": 0,
            "failed": 0,
            "skipped": source_count,
            "detail": "target already matched the source count; no duplicate insert",
        }
    insert_columns = [name for name in shared if name not in self_fk_columns or name in primary_key]
    rows = sqlite_connection.execute(
        f'SELECT {", ".join(chr(34) + name + chr(34) for name in shared)} FROM "{table}"'
    ).fetchall()
    migrated = 0
    failed = 0
    skipped = 0
    errors: list[dict[str, Any]] = []
    column_sql = ", ".join(f'"{name}"' for name in insert_columns)
    placeholders = ", ".join(f":{name}" for name in insert_columns)
    conflict = ""
    if primary_key:
        pk_sql = ", ".join(f'"{name}"' for name in primary_key)
        conflict = f" ON CONFLICT ({pk_sql}) DO NOTHING"
    statement = text(f'INSERT INTO "{table}" ({column_sql}) VALUES ({placeholders}){conflict}')
    for row in rows:
        payload = {
            name: _adapt(row[name], target_columns[name]["data_type"])
            for name in insert_columns
        }
        try:
            with pg.begin_nested():
                result = pg.execute(statement, payload)
            if result.rowcount == 0:
                skipped += 1
            else:
                migrated += 1
        except Exception as exc:
            failed += 1
            if len(errors) < 5:
                record_id = None
                if len(primary_key) == 1 and row[primary_key[0]] is not None:
                    record_id = str(row[primary_key[0]])
                record = failure_record(exc, table=table, stage="insert", record_id=record_id)
                errors.append(record)
                logger.warning(
                    "migration row rejected category=%s stage=%s table=%s",
                    record["category"],
                    record["stage"],
                    table,
                )
    after = _target_count(pg, table)
    status = "PASS" if failed == 0 and after == source_count else "FAIL"
    return {
        "status": status,
        "source": source_count,
        "target": after,
        "migrated": migrated,
        "failed": failed,
        "skipped": skipped,
        "detail": "One or more rows were not loaded." if errors else "",
        "failures": errors,
        "target_partial": bool(errors),
    }


def _restore_deferred(
    sqlite_connection: sqlite3.Connection,
    pg: Connection,
    table: str,
    source_columns: list[dict[str, Any]],
    target_columns: dict[str, dict[str, Any]],
    primary_key: list[str],
    deferred: list[str],
) -> tuple[int, list[dict[str, Any]]]:
    if not deferred or not primary_key:
        return 0, []
    shared = [column["name"] for column in source_columns if column["name"] in target_columns]
    rows = sqlite_connection.execute(
        f'SELECT {", ".join(chr(34) + name + chr(34) for name in shared)} FROM "{table}"'
    ).fetchall()
    set_sql = ", ".join(f'"{name}" = :{name}' for name in deferred)
    where_sql = " AND ".join(f'"{name}" = :pk_{name}' for name in primary_key)
    update = text(f'UPDATE "{table}" SET {set_sql} WHERE {where_sql}')
    failed = 0
    errors: list[dict[str, Any]] = []
    for row in rows:
        payload = {name: _adapt(row[name], target_columns[name]["data_type"]) for name in deferred}
        for name in primary_key:
            payload[f"pk_{name}"] = _adapt(row[name], target_columns[name]["data_type"])
        try:
            with pg.begin_nested():
                pg.execute(update, payload)
        except Exception as exc:
            failed += 1
            if len(errors) < 5:
                record = failure_record(exc, table=table, stage="restore_foreign_key")
                errors.append(record)
                logger.warning(
                    "migration row rejected category=%s stage=%s table=%s",
                    record["category"],
                    record["stage"],
                    table,
                )
    return failed, errors


def migrate(
    *,
    source: Path,
    target_url: str,
    port: int = 54329,
) -> dict[str, Any]:
    database = database_name_from_url(target_url)
    sqlite_connection = connect_readonly(source)
    engine: Engine = create_engine(target_url)
    try:
        with engine.connect() as probe:
            assert_target(probe, database=database, port=port)
        catalog = None
        with engine.connect() as connection:
            catalog = _postgres_tables(connection)
        source_tables = sqlite_tables(sqlite_connection)
        target_names = set(catalog)
        foreign_keys: list[tuple[str, str, str]] = []
        for name, meta in catalog.items():
            for item in meta.get("foreign_keys", []):
                foreign_keys.append((name, item["parent"], item["column"]))
        ordering_keys = [
            (child, parent, column)
            for child, parent, column in foreign_keys
            if column not in set(_nullable_foreign_keys(catalog[child]))
        ]
        shared_tables = [name for name in source_tables if name in target_names]
        ordered, cyclic = load_order(shared_tables, ordering_keys)
        results: list[dict[str, Any]] = []
        for table in ordered:
            source_columns = sqlite_columns(sqlite_connection, table)
            deferred = [
                column
                for column in _nullable_foreign_keys(catalog[table])
                if column in {item["name"] for item in source_columns}
            ]
            with engine.begin() as connection:
                outcome = _insert_table(
                    sqlite_connection,
                    connection,
                    table,
                    source_columns,
                    catalog[table]["columns"],
                    catalog[table].get("primary_key", []),
                    set(deferred),
                )
            outcome["table"] = table
            outcome["classification"] = (
                "tenant-owned"
                if "tenant_id" in catalog[table]["columns"]
                else "global"
            )
            if table in cyclic:
                outcome["detail"] = (outcome.get("detail") or "") + " cycle in foreign keys"
            results.append(outcome)
        with engine.begin() as connection:
            for outcome in results:
                table = outcome["table"]
                source_columns = sqlite_columns(sqlite_connection, table)
                deferred = [
                    column
                    for column in _nullable_foreign_keys(catalog[table])
                    if column in {item["name"] for item in source_columns}
                ]
                failed, errors = _restore_deferred(
                    sqlite_connection,
                    connection,
                    table,
                    source_columns,
                    catalog[table]["columns"],
                    catalog[table].get("primary_key", []),
                    deferred,
                )
                outcome["failed"] = int(outcome.get("failed") or 0) + failed
                outcome.setdefault("failures", []).extend(errors)
                outcome["target"] = _target_count(connection, table)
                if outcome["failed"] or int(outcome["target"] or 0) != int(outcome.get("source") or 0):
                    outcome["status"] = "FAIL"
                    if not outcome.get("detail"):
                        outcome["detail"] = "One or more rows were not loaded."
                elif outcome["status"] != "NOT MIGRATED":
                    outcome["status"] = "PASS"
                    if table in cyclic:
                        outcome["detail"] = "nullable foreign keys restored after the dependency cycle"
        missing_from_target = [name for name in source_tables if name not in target_names]
        for name in missing_from_target:
            results.append(
                {
                    "table": name,
                    "status": "NOT MIGRATED",
                    "source": count_rows(sqlite_connection, name),
                    "target": None,
                    "migrated": 0,
                    "failed": 0,
                    "skipped": count_rows(sqlite_connection, name),
                    "classification": "unclassified-sqlite-only",
                    "detail": "present in SQLite and absent from the PostgreSQL baseline",
                }
            )
        summary = _summarize(results)
        summary["database"] = database
        summary["port"] = port
        summary["role"] = MIGRATION_ROLE
        summary["cyclic_tables"] = cyclic
        return summary
    finally:
        sqlite_connection.close()
        engine.dispose()


def _summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    def total(key: str) -> int:
        return sum(int(item.get(key) or 0) for item in results)

    failed_tables = [item["table"] for item in results if item["status"] == "FAIL"]
    not_migrated = [item for item in results if item["status"] == "NOT MIGRATED"]
    critical_missing = [
        item["table"]
        for item in not_migrated
        if int(item.get("source") or 0) > 0
    ]
    overall = "PASS"
    if failed_tables or critical_missing:
        overall = "FAIL"
    return {
        "overall": overall,
        "tables": results,
        "source_tables": len(results),
        "passed_tables": sum(1 for item in results if item["status"] == "PASS"),
        "failed_tables": failed_tables,
        "not_migrated_with_rows": critical_missing,
        "source_records": total("source"),
        "migrated_records": total("migrated"),
        "failed_records": total("failed"),
        "skipped_records": total("skipped"),
    }
