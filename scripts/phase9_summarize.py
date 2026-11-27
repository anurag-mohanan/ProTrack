import json
from pathlib import Path

report = json.loads(
    Path.home().joinpath(
        "AppData/Local/protrack-pg/rehearsal/protrack-phase9-report.json"
    ).read_text(encoding="utf-8")
)
warnings = [
    item["table"]
    for item in report["reconcile"]["tables"]
    if item["status"] != "PASS"
]
deltas = [
    item
    for item in report["reconcile"]["tables"]
    if item.get("source") != item.get("target")
]
print("load", report["load"]["overall"], report["load"]["source_records"], report["load"]["migrated_records"])
print("reconcile", report["reconcile"]["overall"])
print("warnings", len(warnings))
print("count_deltas", len(deltas))
for name in warnings:
    print("WARN", name)
