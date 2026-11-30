import json
from pathlib import Path

report = json.loads(
    Path.home()
    .joinpath("AppData/Local/protrack-pg/rehearsal/protrack-phase10-report.json")
    .read_text(encoding="utf-8")
)
load = report["load"]
checked = report["reconcile"]
print("INTEGRITY", report["integrity"])
print("LOAD", load["overall"], "source", load["source_records"], "migrated", load["migrated_records"], "failed", load["failed_records"])
print("FAILED_TABLES", load.get("failed_tables"))
print("NOT_MIGRATED_WITH_ROWS", load.get("not_migrated_with_rows"))
print("RECONCILE", checked.get("overall"), "warnings", checked.get("warning_tables") or checked.get("warnings"))
interest = {
    "quotes",
    "quote_invoice_lines",
    "quote_payment_lines",
    "expenses",
    "tickets",
    "ticket_comments",
    "document_assets",
    "projects",
    "customers",
    "users",
    "milestones",
    "timesheets",
}
for item in load["tables"]:
    if item["table"] in interest:
        print(
            "TABLE",
            item["table"],
            item["status"],
            "source",
            item.get("source"),
            "target",
            item.get("target"),
        )
print("TENANT_MISMATCHES", len(checked.get("tenant_mismatches") or []))
print("FK_ORPHANS", len(checked.get("foreign_key_orphans") or []))
print("CROSS_TENANT", len(checked.get("cross_tenant_relationships") or []))
from collections import Counter

print("RECONCILE_STATUS", dict(Counter(item.get("status") for item in checked["tables"])))
