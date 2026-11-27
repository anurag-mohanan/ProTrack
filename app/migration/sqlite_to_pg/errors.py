"""Sanitized migration failures.

Reports keep a category, a stage, and a table. They do not include the
database message, SQL text, parameters, or connection strings.
"""

from __future__ import annotations

from typing import Any


def error_category(exc: BaseException) -> str:
    """Classify by exception type only. The message is not inspected."""
    name = type(exc).__name__.lower()
    if "integrity" in name:
        return "constraint"
    if "data" in name:
        return "type"
    return "database_error"


def failure_record(
    exc: BaseException,
    *,
    table: str,
    stage: str,
    record_id: str | None = None,
) -> dict[str, Any]:
    """A report row that is safe to print."""
    category = error_category(exc)
    safe_id = None
    if record_id and len(record_id) <= 80 and all(ch.isalnum() or ch in "-_" for ch in record_id):
        safe_id = record_id
    return {
        "category": category,
        "stage": stage,
        "table": table,
        "record_id": safe_id,
        "retryable": category in {"constraint", "type", "database_error"},
        "target_partial": True,
        "message": "The row was not loaded. Review the migration category for this table.",
    }
