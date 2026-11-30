import json
from collections import Counter
from pathlib import Path

data = json.loads(
    Path.home()
    .joinpath("AppData/Local/protrack-pg/rehearsal/protrack-phase11-file-audit.json")
    .read_text(encoding="utf-8")
)
print("FILES", len(data["files"]))
print("DUPLICATE_GROUPS", data["duplicate_groups"])
print("FOLDERS", dict(Counter(item["folder"] for item in data["files"])))
print("ELIGIBLE", sum(1 for item in data["files"] if item["migration_eligible"]))
