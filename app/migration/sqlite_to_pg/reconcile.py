"""Compare a loaded PostgreSQL target with its SQLite source."""

from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.migration.sqlite_to_pg.errors import error_category
from app.migration.sqlite_to_pg.inventory import sqlite_columns, sqlite_tables
from app.migration.sqlite_to_pg.loader import FINANCIAL_TABLES
from app.migration.sqlite_to_pg.types import type_pair_status


def _uuid_key(value: object) -> str:
    text_value = "" if value is None else str(value)
    if len(text_value) == 32 and "-" not in text_value:
        return (
            f"{text_value[0:8]}-{text_value[8:12]}-{text_value[12:16]}-"
            f"{text_value[16:20]}-{text_value[20:32]}"
        )
    return text_value


def _sum_column(connection: sqlite3.Connection, table: str, column: str) -> Decimal | None:
    try:
        row = connection.execute(f'SELECT SUM("{column}") FROM "{table}"').fetchone()
    except sqlite3.Error:
        return None
    if row is None or row[0] is None:
        return Decimal("0")
    return Decimal(str(row[0]))


def _quote_ident(name: str) -> str:
    if not name or not name.replace("_", "").isalnum() or name[0].isdigit():
        raise ValueError("unsafe identifier")
    return f'"{name}"'


def _foreign_key_report(
    pg: Connection,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Orphans and cross-tenant links from pg_constraint, including composite keys."""
    rows = pg.execute(
        text(
            """
            SELECT c.conname,
                   src.relname AS child,
                   tgt.relname AS parent,
                   (
                       SELECT array_agg(a.attname ORDER BY k.ord)
                       FROM unnest(c.conkey) WITH ORDINALITY AS k(attnum, ord)
                       JOIN pg_attribute a
                         ON a.attrelid = c.conrelid AND a.attnum = k.attnum
                   ) AS child_cols,
                   (
                       SELECT array_agg(a.attname ORDER BY k.ord)
                       FROM unnest(c.confkey) WITH ORDINALITY AS k(attnum, ord)
                       JOIN pg_attribute a
                         ON a.attrelid = c.confrelid AND a.attnum = k.attnum
                   ) AS parent_cols
            FROM pg_constraint c
            JOIN pg_class src ON src.oid = c.conrelid
            JOIN pg_class tgt ON tgt.oid = c.confrelid
            JOIN pg_namespace n ON n.oid = src.relnamespace
            WHERE c.contype = 'f' AND n.nspname = 'public'
            """
        )
    ).all()
    tenant_tables = {
        row[0]
        for row in pg.execute(
            text(
                "SELECT table_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND column_name = 'tenant_id'"
            )
        ).all()
    }
    orphans: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    cross: list[dict[str, Any]] = []
    for name, child, parent, child_cols, parent_cols in rows:
        relationship = {
            "constraint": name,
            "child": child,
            "parent": parent,
            "child_columns": list(child_cols or []),
            "parent_columns": list(parent_cols or []),
        }
        try:
            child_sql = [_quote_ident(column) for column in relationship["child_columns"]]
            parent_sql = [_quote_ident(column) for column in relationship["parent_columns"]]
            if not child_sql or len(child_sql) != len(parent_sql):
                raise ValueError("incomplete key")
            present = " AND ".join(f'c.{column} IS NOT NULL' for column in child_sql)
            match = " AND ".join(
                f"p.{parent_column} = c.{child_column}"
                for child_column, parent_column in zip(child_sql, parent_sql, strict=True)
            )
            orphan_count = pg.execute(
                text(
                    f'SELECT COUNT(*) FROM {_quote_ident(child)} c '
                    f"WHERE {present} AND NOT EXISTS ("
                    f'SELECT 1 FROM {_quote_ident(parent)} p WHERE {match})'
                )
            ).scalar()
            if int(orphan_count or 0):
                orphans.append({**relationship, "orphans": int(orphan_count), "status": "FAIL"})
            if child in tenant_tables and parent in tenant_tables:
                cross_count = pg.execute(
                    text(
                        f'SELECT COUNT(*) FROM {_quote_ident(child)} c '
                        f'JOIN {_quote_ident(parent)} p ON {match} '
                        "WHERE c.tenant_id IS DISTINCT FROM p.tenant_id"
                    )
                ).scalar()
                if int(cross_count or 0):
                    cross.append({**relationship, "rows": int(cross_count), "status": "FAIL"})
        except Exception as exc:
            pg.rollback()
            blocked.append({**relationship, "status": "NOT VALIDATED", "category": error_category(exc)})
    return orphans, blocked, cross


def reconcile(
    sqlite_connection: sqlite3.Connection,
    pg: Connection,
) -> dict[str, Any]:
    source_tables = sqlite_tables(sqlite_connection)
    table_reports = []
    tenant_mismatches = []
    for table in source_tables:
        columns = {column["name"] for column in sqlite_columns(sqlite_connection, table)}
        exists = pg.execute(
            text(
                "SELECT 1 FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_name = :name"
            ),
            {"name": table},
        ).scalar()
        source_count = int(
            sqlite_connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        )
        if not exists:
            table_reports.append(
                {
                    "table": table,
                    "status": "NOT MIGRATED" if source_count else "NOT APPLICABLE",
                    "source": source_count,
                    "target": None,
                }
            )
            continue
        target_count = int(pg.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar() or 0)
        status = "PASS" if source_count == target_count else "FAIL"
        report: dict[str, Any] = {
            "table": table,
            "status": status,
            "source": source_count,
            "target": target_count,
        }
        if "tenant_id" in columns:
            source_tenants = {
                _uuid_key(row[0]): int(row[1])
                for row in sqlite_connection.execute(
                    f'SELECT tenant_id, COUNT(*) FROM "{table}" GROUP BY tenant_id'
                )
            }
            target_rows = pg.execute(
                text(f'SELECT tenant_id::text, COUNT(*) FROM "{table}" GROUP BY tenant_id')
            ).all()
            target_tenants = {row[0]: int(row[1]) for row in target_rows}
            if source_tenants != target_tenants:
                status = "FAIL"
                report["status"] = status
                tenant_mismatches.append(table)
                report["tenant_delta"] = {
                    "source": source_tenants,
                    "target": target_tenants,
                }
        if table in FINANCIAL_TABLES and status == "PASS":
            numeric = [
                column["name"]
                for column in sqlite_columns(sqlite_connection, table)
                if "amount" in column["name"] or column["name"].endswith("_hours")
            ]
            sums = {}
            for column in numeric[:8]:
                source_sum = _sum_column(sqlite_connection, table, column)
                target_sum = pg.execute(text(f'SELECT COALESCE(SUM("{column}"), 0) FROM "{table}"')).scalar()
                target_decimal = Decimal(str(target_sum or 0))
                if source_sum is not None and source_sum != target_decimal:
                    report["status"] = "FAIL"
                    sums[column] = {"source": str(source_sum), "target": str(target_decimal)}
            if sums:
                report["amount_delta"] = sums
        pg_types = {
            row[0]: row[1]
            for row in pg.execute(
                text(
                    "SELECT column_name, data_type FROM information_schema.columns "
                    "WHERE table_schema = 'public' AND table_name = :name"
                ),
                {"name": table},
            ).all()
        }
        reviews = []
        for column in sqlite_columns(sqlite_connection, table):
            pg_type = pg_types.get(column["name"])
            if pg_type is None:
                continue
            if type_pair_status(column["type"], pg_type) == "review":
                reviews.append({"column": column["name"], "sqlite": column["type"], "postgres": pg_type})
        if reviews and report["status"] == "PASS":
            report["status"] = "WARNING"
            report["type_review"] = reviews
        table_reports.append(report)

    fk_failures, fk_blocked, cross_tenant = _foreign_key_report(pg)

    failed = [item["table"] for item in table_reports if item["status"] == "FAIL"]
    not_migrated = [
        item["table"]
        for item in table_reports
        if item["status"] == "NOT MIGRATED" and int(item.get("source") or 0) > 0
    ]
    overall = "FAIL" if failed or not_migrated or fk_failures or fk_blocked or cross_tenant else "PASS"
    return {
        "overall": overall,
        "tables": table_reports,
        "failed_tables": failed,
        "not_migrated_with_rows": not_migrated,
        "tenant_mismatches": tenant_mismatches,
        "foreign_key_orphans": fk_failures,
        "foreign_keys_not_validated": fk_blocked,
        "cross_tenant_relationships": cross_tenant,
        "source_records": sum(int(item.get("source") or 0) for item in table_reports),
        "target_records": sum(int(item.get("target") or 0) for item in table_reports if item.get("target") is not None),
    }
