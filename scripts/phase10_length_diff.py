"""Length-only comparison of the columns that changed after the Phase 9 snapshot."""

from __future__ import annotations

import sqlite3
from pathlib import Path

LIVE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
SNAPSHOT = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase9-snapshot.db"
PAIRS = (
    ("org_departments", "updated_at"),
    ("team_commercial_terms", "notes"),
    ("team_commercial_terms", "updated_at"),
    ("teams", "description"),
    ("teams", "updated_at"),
)


def open_ro(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    return connection


def lengths(connection: sqlite3.Connection, table: str, column: str) -> list[int | None]:
    values = []
    for (value,) in connection.execute(f'SELECT "{column}" FROM "{table}" ORDER BY rowid'):
        if value is None:
            values.append(None)
        else:
            values.append(len(str(value)))
    return values


def main() -> None:
    live = open_ro(LIVE)
    snap = open_ro(SNAPSHOT)
    try:
        for table, column in PAIRS:
            left = lengths(live, table, column)
            right = lengths(snap, table, column)
            diffs = sum(1 for a, b in zip(left, right) if a != b)
            print(f"{table}.{column} rows={len(left)} differing_lengths={diffs}")
    finally:
        live.close()
        snap.close()


if __name__ == "__main__":
    main()
