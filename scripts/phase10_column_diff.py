"""Report which columns differ, without printing cell values."""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

LIVE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
SNAPSHOT = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase9-snapshot.db"
TABLES = ("org_departments", "team_commercial_terms", "teams")


def open_ro(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    return connection


def column_hashes(connection: sqlite3.Connection, table: str) -> dict[str, str]:
    columns = [row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')]
    result = {}
    for column in columns:
        digest = hashlib.sha256()
        for (value,) in connection.execute(f'SELECT "{column}" FROM "{table}" ORDER BY rowid'):
            digest.update(repr(value).encode("utf-8", errors="replace"))
            digest.update(b"\n")
        result[column] = digest.hexdigest()
    return result


def main() -> None:
    live = open_ro(LIVE)
    snap = open_ro(SNAPSHOT)
    try:
        for table in TABLES:
            live_cols = column_hashes(live, table)
            snap_cols = column_hashes(snap, table)
            print("TABLE", table)
            print("COLUMNS", ",".join(live_cols))
            for name in live_cols:
                mark = "SAME" if live_cols[name] == snap_cols.get(name) else "DIFF"
                print(f"  {mark} {name}")
    finally:
        live.close()
        snap.close()


if __name__ == "__main__":
    main()
