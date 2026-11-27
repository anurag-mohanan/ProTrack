"""Read-only access to a SQLite migration source.

The original Prosohm file is refused. Connections use SQLite URI mode=ro and
PRAGMA query_only so the loader cannot write, create tables, or run phase sync.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

ORIGINAL_DATABASE_NAME = "protrack.db"


def _original_candidates() -> set[Path]:
    cwd = Path.cwd().resolve()
    return {
        (cwd / ORIGINAL_DATABASE_NAME).resolve(),
        (cwd / "ProTrack" / ORIGINAL_DATABASE_NAME).resolve(),
    }


def assert_source_is_copy(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise RuntimeError(f"SQLite source does not exist: {resolved}")
    if resolved.name == ORIGINAL_DATABASE_NAME and resolved in _original_candidates():
        raise RuntimeError(
            "Refusing to open the original Prosohm database. "
            "Use the verified copy and keep the original untouched."
        )
    if resolved.name == ORIGINAL_DATABASE_NAME and "rehearsal" not in str(resolved).lower():
        raise RuntimeError(
            "Refusing a database named protrack.db that is not in the rehearsal copy folder."
        )
    return resolved


def connect_readonly(path: Path) -> sqlite3.Connection:
    resolved = assert_source_is_copy(path)
    uri = resolved.as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only = ON")
    probe = connection.execute("PRAGMA query_only").fetchone()
    if probe is None or int(probe[0]) != 1:
        connection.close()
        raise RuntimeError("SQLite connection is not query-only.")
    return connection


def integrity_report(connection: sqlite3.Connection) -> dict[str, object]:
    integrity = connection.execute("PRAGMA integrity_check").fetchone()
    foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
    journal = connection.execute("PRAGMA journal_mode").fetchone()
    return {
        "integrity_check": None if integrity is None else integrity[0],
        "foreign_key_violations": len(foreign_keys),
        "journal_mode": None if journal is None else journal[0],
    }
