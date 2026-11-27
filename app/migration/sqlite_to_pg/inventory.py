"""SQLite catalog compared with PostgreSQL tables."""

from __future__ import annotations

import sqlite3
from typing import Any


def sqlite_tables(connection: sqlite3.Connection) -> list[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"
    ).fetchall()
    return [row[0] for row in rows]


def sqlite_objects(connection: sqlite3.Connection) -> dict[str, list[str]]:
    def names(kind: str) -> list[str]:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = ? ORDER BY 1",
            (kind,),
        ).fetchall()
        return [row[0] for row in rows]

    return {"views": names("view"), "triggers": names("trigger")}


def sqlite_columns(connection: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    rows = connection.execute(f'PRAGMA table_info("{table}")').fetchall()
    return [
        {
            "name": row[1],
            "type": row[2],
            "not_null": bool(row[3]),
            "default": row[4],
            "primary_key": bool(row[5]),
        }
        for row in rows
    ]


def count_rows(connection: sqlite3.Connection, table: str) -> int:
    row = connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()
    return int(row[0] if row is not None else 0)
