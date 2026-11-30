"""Read-only Phase 11 evidence. Does not write the live database or any upload."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

LIVE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
SNAPSHOT = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase10-snapshot.db"
UPLOADS = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\uploads")
OUT = Path.home() / "AppData/Local/protrack-pg/rehearsal/protrack-phase11-file-audit.json"

FINANCE = (
    "quotes",
    "quote_lines",
    "quote_invoice_lines",
    "quote_payment_lines",
    "quote_payment_milestones",
    "expenses",
    "budgets",
    "finance_plan_lines",
    "invoices",
    "invoice_lines",
    "payments",
)
TICKET = (
    "tickets",
    "ticket_comments",
    "ticket_assignments",
    "ticket_attachments",
    "ticket_sla_policies",
)


def open_ro(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    return connection


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def table_names(connection: sqlite3.Connection) -> list[str]:
    return [
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1"
        )
    ]


def describe(connection: sqlite3.Connection, name: str) -> dict:
    columns = list(connection.execute(f'PRAGMA table_info("{name}")'))
    fks = list(connection.execute(f'PRAGMA foreign_key_list("{name}")'))
    count = int(connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0])
    pk = [row[1] for row in columns if row[5]]
    return {
        "count": count,
        "primary_key": pk,
        "tenant_id": any(row[1] == "tenant_id" for row in columns),
        "foreign_keys": [f"{row[3]} -> {row[2]}.{row[4]}" for row in fks],
    }


def main() -> None:
    stat = LIVE.stat()
    print("LIVE_SIZE", stat.st_size)
    print("LIVE_MTIME", datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat())
    print("LIVE_SHA256", sha256(LIVE))
    print("LIVE_INTEGRITY_PENDING")
    live = open_ro(LIVE)
    snap = open_ro(SNAPSHOT) if SNAPSHOT.is_file() else None
    try:
        print("INTEGRITY", live.execute("PRAGMA integrity_check").fetchone()[0])
        print("FK", len(live.execute("PRAGMA foreign_key_check").fetchall()))
        print("JOURNAL", live.execute("PRAGMA journal_mode").fetchone()[0])
        names = table_names(live)
        interest = []
        for name in names:
            lower = name.lower()
            if any(
                token in lower
                for token in (
                    "quote",
                    "invoice",
                    "payment",
                    "expense",
                    "ticket",
                    "document",
                    "attachment",
                    "upload",
                )
            ):
                interest.append(name)
        print("INTEREST_TABLES", ",".join(interest))
        for name in interest:
            info = describe(live, name)
            snap_count = None
            if snap is not None and name in table_names(snap):
                snap_count = int(snap.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0])
            print(
                f"TABLE {name} live={info['count']} snap10={snap_count} "
                f"pk={','.join(info['primary_key']) or '-'} tenant={info['tenant_id']} "
                f"fk={len(info['foreign_keys'])}"
            )
        # Non-null filename-like columns, counts only.
        for name in names:
            for column in live.execute(f'PRAGMA table_info("{name}")'):
                col = column[1].lower()
                if any(token in col for token in ("filename", "file_name", "storage_key", "file_path", "attachment")):
                    filled = int(
                        live.execute(
                            f'SELECT COUNT(*) FROM "{name}" WHERE "{column[1]}" IS NOT NULL AND "{column[1]}" != \'\''
                        ).fetchone()[0]
                    )
                    if filled:
                        print(f"FILECOL {name}.{column[1]} filled={filled}")
    finally:
        live.close()
        if snap is not None:
            snap.close()

    groups: Counter[str] = Counter()
    hashes: dict[str, list[str]] = defaultdict(list)
    records = []
    if UPLOADS.is_dir():
        for path in UPLOADS.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(UPLOADS).as_posix()
            folder = relative.split("/", 1)[0]
            digest = sha256(path)
            groups[folder] += 1
            hashes[digest].append(relative)
            records.append(
                {
                    "path": relative,
                    "folder": folder,
                    "size": path.stat().st_size,
                    "sha256": digest,
                    "classification": "ORPHANED",
                    "migration_eligible": False,
                    "tenant_id": None,
                    "database_reference": None,
                }
            )
    duplicate_files = sum(len(paths) for paths in hashes.values() if len(paths) > 1)
    print("UPLOAD_FILES", len(records))
    print("DUPLICATE_FILES", duplicate_files)
    for folder, count in sorted(groups.items()):
        print(f"FOLDER {folder} {count}")
    OUT.write_text(json.dumps({"files": records, "duplicate_groups": sum(1 for paths in hashes.values() if len(paths) > 1)}, indent=2), encoding="utf-8")
    print("AUDIT_WRITTEN", OUT)


if __name__ == "__main__":
    main()
