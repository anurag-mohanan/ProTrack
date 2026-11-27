"""Read-only inventory and SQLite backup of the Prosohm source.

Opens the original database with URI mode=ro. Writes only the snapshot file.
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
DEST_DIR = Path.home() / "AppData" / "Local" / "protrack-pg" / "rehearsal"
DEST = DEST_DIR / "protrack-phase9-snapshot.db"
TABLES = (
    "users",
    "customers",
    "contacts",
    "projects",
    "project_milestones",
    "timesheets",
    "timesheet_entries",
    "quotes",
    "quote_invoice_lines",
    "quote_payment_lines",
    "quote_payment_milestones",
    "expenses",
    "tickets",
    "ticket_comments",
    "document_assets",
    "training_courses",
    "assets",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"missing source {SOURCE}")
    before = {
        "size": SOURCE.stat().st_size,
        "mtime": datetime.fromtimestamp(SOURCE.stat().st_mtime, timezone.utc).isoformat(),
        "sha256": sha256(SOURCE),
    }
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    if DEST.exists():
        raise SystemExit(f"snapshot already exists: {DEST}")
    source = sqlite3.connect(f"{SOURCE.resolve().as_uri()}?mode=ro", uri=True)
    source.execute("PRAGMA query_only = ON")
    target = sqlite3.connect(DEST)
    try:
        with target:
            source.backup(target)
    finally:
        target.close()
        source.close()
    after = {
        "size": SOURCE.stat().st_size,
        "mtime": datetime.fromtimestamp(SOURCE.stat().st_mtime, timezone.utc).isoformat(),
        "sha256": sha256(SOURCE),
    }
    if before != after:
        raise SystemExit("original database changed during snapshot")
    check = sqlite3.connect(f"{DEST.resolve().as_uri()}?mode=ro", uri=True)
    integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
    fk = len(check.execute("PRAGMA foreign_key_check").fetchall())
    journal = check.execute("PRAGMA journal_mode").fetchone()[0]
    tables = [
        row[0]
        for row in check.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"
        )
    ]
    counts = {}
    for name in TABLES:
        if name in tables:
            counts[name] = check.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        else:
            counts[name] = "MISSING"
    total = 0
    for name in tables:
        total += check.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    check.close()
    print("SOURCE", SOURCE)
    print("SOURCE_SHA256", before["sha256"])
    print("SOURCE_SIZE", before["size"])
    print("SOURCE_MTIME", before["mtime"])
    print("SOURCE_UNCHANGED", before == after)
    print("SNAPSHOT", DEST)
    print("SNAPSHOT_SHA256", sha256(DEST))
    print("SNAPSHOT_SIZE", DEST.stat().st_size)
    print("INTEGRITY", integrity)
    print("FK_VIOLATIONS", fk)
    print("JOURNAL", journal)
    print("TABLES", len(tables))
    print("ROWS", total)
    for name, count in counts.items():
        print(f"COUNT {name} {count}")


if __name__ == "__main__":
    main()
