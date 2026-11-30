"""Read-only comparison of the live SQLite file with the Phase 10 snapshot record."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

LIVE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
SNAPSHOT = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase10-snapshot.db"
DUMP = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase10.dump"
RECORDED_LIVE = "10234a749deecbc6f63ac474a2e0b36237360ba123f24697ad1b5337a29a3162"
RECORDED_SNAPSHOT = "608e02be5f2b4d35fc38d9d8e9e8fb0632a66ad5dca6250954dea0fc50b8834a"
RECORDED_DUMP = "4cae9f8f8702f18b4da2874be999d5019bb95afc0822764613c8346e8f547ce3"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def show(label: str, path: Path, recorded: str) -> None:
    if not path.is_file():
        print(label, "MISSING")
        return
    current = sha256(path)
    stat = path.stat()
    print(label, "SIZE", stat.st_size)
    print(label, "MTIME", datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat())
    print(label, "SHA256", current)
    print(label, "MATCHES_RECORD", current == recorded)


def main() -> None:
    show("LIVE", LIVE, RECORDED_LIVE)
    show("SNAPSHOT", SNAPSHOT, RECORDED_SNAPSHOT)
    show("DUMP", DUMP, RECORDED_DUMP)


if __name__ == "__main__":
    main()
