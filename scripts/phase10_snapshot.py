"""Consistent SQLite snapshot for Phase 10. Does not overwrite the Phase 9 snapshot."""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
DEST_DIR = Path.home() / "AppData" / "Local" / "protrack-pg" / "rehearsal"
DEST = DEST_DIR / "protrack-phase10-snapshot.db"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"missing source {SOURCE}")
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    if DEST.exists():
        raise SystemExit(f"snapshot already exists: {DEST}")
    before = (SOURCE.stat().st_size, SOURCE.stat().st_mtime_ns, sha256(SOURCE))
    source = sqlite3.connect(f"{SOURCE.resolve().as_uri()}?mode=ro", uri=True)
    source.execute("PRAGMA query_only = ON")
    target = sqlite3.connect(DEST)
    try:
        with target:
            source.backup(target)
    finally:
        target.close()
        source.close()
    after = (SOURCE.stat().st_size, SOURCE.stat().st_mtime_ns, sha256(SOURCE))
    if before != after:
        raise SystemExit("original database changed during snapshot")
    check = sqlite3.connect(f"{DEST.resolve().as_uri()}?mode=ro", uri=True)
    check.execute("PRAGMA query_only = ON")
    integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
    fk = len(check.execute("PRAGMA foreign_key_check").fetchall())
    tables = check.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchone()[0]
    check.close()
    print("SOURCE_SHA256", before[2])
    print("SOURCE_SIZE", before[0])
    print("SOURCE_UNCHANGED", True)
    print("SNAPSHOT", DEST)
    print("SNAPSHOT_SHA256", sha256(DEST))
    print("SNAPSHOT_SIZE", DEST.stat().st_size)
    print("INTEGRITY", integrity)
    print("FK_VIOLATIONS", fk)
    print("TABLES", tables)
    print("TAKEN", datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    main()
