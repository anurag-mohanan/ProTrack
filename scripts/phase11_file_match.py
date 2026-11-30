"""Match import-history filenames to uploads without printing names."""

import sqlite3
from pathlib import Path

LIVE = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
UPLOADS = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\uploads")
connection = sqlite3.connect(f"{LIVE.resolve().as_uri()}?mode=ro", uri=True)
connection.execute("PRAGMA query_only = ON")
names = [
    row[0]
    for row in connection.execute(
        "SELECT filename FROM timesheet_import_history WHERE filename IS NOT NULL AND filename != ''"
    )
]
names_on_disk = {path.name for path in UPLOADS.rglob("*") if path.is_file()}
matched = sum(1 for name in names if name in names_on_disk)
print("IMPORT_FILENAMES", len(names))
print("MATCHED_ON_DISK", matched)
print("UNMATCHED", len(names) - matched)
extra = [
    row[0]
    for row in connection.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type='table' AND (
            lower(name) LIKE '%budget%' OR lower(name) LIKE '%finance%'
            OR lower(name) LIKE '%invoice%' OR lower(name) LIKE '%payment%'
        )
        ORDER BY 1
        """
    )
]
for name in extra:
    count = connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    print(f"EXTRA {name} {count}")
connection.close()
