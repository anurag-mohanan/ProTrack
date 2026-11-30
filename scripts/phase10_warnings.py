import json
from pathlib import Path

report = json.loads(
    Path.home()
    .joinpath("AppData/Local/protrack-pg/rehearsal/protrack-phase10-report.json")
    .read_text(encoding="utf-8")
)
for item in report["reconcile"]["tables"]:
    if item.get("status") == "WARNING":
        print(item["table"], item.get("detail") or item.get("reason") or "")
