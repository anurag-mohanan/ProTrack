"""Hash each table's rows without printing values.

Explains a file-size change when row counts are unchanged.
"""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

LIVE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
SNAPSHOT = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase9-snapshot.db"


def open_ro(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    return connection


def table_hash(connection: sqlite3.Connection, name: str) -> str:
    digest = hashlib.sha256()
    for row in connection.execute(f'SELECT * FROM "{name}"'):
        digest.update(repr(row).encode("utf-8", errors="replace"))
        digest.update(b"\n")
    return digest.hexdigest()


def meta(connection: sqlite3.Connection) -> dict[str, object]:
    return {
        "page_size": connection.execute("PRAGMA page_size").fetchone()[0],
        "page_count": connection.execute("PRAGMA page_count").fetchone()[0],
        "freelist": connection.execute("PRAGMA freelist_count").fetchone()[0],
        "schema_version": connection.execute("PRAGMA schema_version").fetchone()[0],
    }


def main() -> None:
    live = open_ro(LIVE)
    snap = open_ro(SNAPSHOT)
    try:
        print("LIVE_META", meta(live))
        print("SNAP_META", meta(snap))
        names = [
            row[0]
            for row in live.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"
            )
        ]
        changed = []
        for name in names:
            live_hash = table_hash(live, name)
            snap_hash = table_hash(snap, name)
            if live_hash != snap_hash:
                changed.append(name)
        print("CONTENT_CHANGES", len(changed))
        for name in changed:
            print("CHANGED", name)
    finally:
        live.close()
        snap.close()


if __name__ == "__main__":
    main()
