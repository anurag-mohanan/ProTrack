"""Read-only comparison of the live SQLite file and the Phase 9 snapshot.

Does not open the live file for writing.
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

LIVE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
SNAPSHOT = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase9-snapshot.db"
INTEREST = (
    "quotes",
    "quote_invoice_lines",
    "quote_payment_lines",
    "quote_payment_milestones",
    "expenses",
    "tickets",
    "ticket_comments",
    "document_assets",
    "projects",
    "customers",
    "users",
    "milestones",
    "timesheets",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def open_ro(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    return connection


def counts(connection: sqlite3.Connection) -> dict[str, int]:
    names = [
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    ]
    return {
        name: int(connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0])
        for name in names
    }


def main() -> None:
    print("LIVE", LIVE)
    print("LIVE_EXISTS", LIVE.is_file())
    print("LIVE_SIZE", LIVE.stat().st_size)
    print("LIVE_MTIME", datetime.fromtimestamp(LIVE.stat().st_mtime, timezone.utc).isoformat())
    print("LIVE_SHA256", sha256(LIVE))
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(LIVE) + suffix)
        print(f"SIDECAR {suffix} exists={sidecar.exists()} size={sidecar.stat().st_size if sidecar.exists() else 0}")
    siblings = sorted(LIVE.parent.glob("*.db"))
    print("DB_FILES", ",".join(path.name for path in siblings))
    live = open_ro(LIVE)
    snap = open_ro(SNAPSHOT)
    try:
        live_meta = {
            "integrity": live.execute("PRAGMA integrity_check").fetchone()[0],
            "journal": live.execute("PRAGMA journal_mode").fetchone()[0],
            "fk": len(live.execute("PRAGMA foreign_key_check").fetchall()),
        }
        snap_meta = {
            "integrity": snap.execute("PRAGMA integrity_check").fetchone()[0],
            "journal": snap.execute("PRAGMA journal_mode").fetchone()[0],
        }
        print("LIVE_META", live_meta)
        print("SNAP_META", snap_meta)
        live_counts = counts(live)
        snap_counts = counts(snap)
        print("LIVE_TABLES", len(live_counts), "SNAP_TABLES", len(snap_counts))
        print("LIVE_ROWS", sum(live_counts.values()), "SNAP_ROWS", sum(snap_counts.values()))
        only_live = sorted(set(live_counts) - set(snap_counts))
        only_snap = sorted(set(snap_counts) - set(live_counts))
        print("ONLY_LIVE_TABLES", ",".join(only_live) or "-")
        print("ONLY_SNAP_TABLES", ",".join(only_snap) or "-")
        changed = [
            name
            for name in sorted(set(live_counts) & set(snap_counts))
            if live_counts[name] != snap_counts[name]
        ]
        print("COUNT_CHANGES", len(changed))
        for name in changed:
            print(f"DELTA {name} live={live_counts[name]} snap={snap_counts[name]}")
        for name in INTEREST:
            print(
                f"INTEREST {name} live={live_counts.get(name, 'MISSING')} "
                f"snap={snap_counts.get(name, 'MISSING')}"
            )
    finally:
        live.close()
        snap.close()


if __name__ == "__main__":
    main()
