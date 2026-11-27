"""Explicit SQLite and PostgreSQL comparison rules.

These helpers do not rewrite stored values. They only decide whether two
already loaded values are the same under a documented rule.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any


def _as_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, float):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def decimals_equal(left: Any, right: Any) -> bool:
    """Money and other exact numbers. Floats are not accepted as money."""
    left_decimal = _as_decimal(left)
    right_decimal = _as_decimal(right)
    if left_decimal is None or right_decimal is None:
        return False
    return left_decimal == right_decimal


def parse_temporal(value: Any) -> tuple[str, datetime | date | None]:
    """Return ``(kind, value)``.

    ``kind`` is ``none``, ``date``, ``naive``, ``aware``, or ``unparsed``.
    A SQLite string with no offset stays naive. It is not assumed to be UTC.
    """
    if value is None:
        return "none", None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return "naive", value
        return "aware", value.astimezone(timezone.utc)
    if isinstance(value, date):
        return "date", value
    text_value = str(value).strip()
    if not text_value:
        return "none", None
    if len(text_value) == 10 and text_value[4] == "-" and text_value[7] == "-":
        try:
            return "date", date.fromisoformat(text_value)
        except ValueError:
            return "unparsed", None
    normalized = text_value.replace(" ", "T")
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return "unparsed", None
    if parsed.tzinfo is None:
        return "naive", parsed
    return "aware", parsed.astimezone(timezone.utc)


def temporals_equal(left: Any, right: Any) -> str:
    """``equal``, ``different``, or ``not_comparable``.

    Naive and aware values are not treated as equal. A date equals a
    naive or aware timestamp only when the time is midnight and the
    timestamp is not given a different calendar day by a zone conversion
    that we refuse to invent: a date matches a naive midnight, and a date
    matches an aware midnight UTC. Any other mix is ``not_comparable``.
    """
    left_kind, left_value = parse_temporal(left)
    right_kind, right_value = parse_temporal(right)
    if left_kind == "unparsed" or right_kind == "unparsed":
        return "not_comparable"
    if left_kind == "none" or right_kind == "none":
        return "equal" if left_kind == right_kind else "different"
    if left_kind == right_kind:
        return "equal" if left_value == right_value else "different"
    date_side = None
    other_kind = None
    other_value = None
    if left_kind == "date":
        date_side = left_value
        other_kind, other_value = right_kind, right_value
    elif right_kind == "date":
        date_side = right_value
        other_kind, other_value = left_kind, left_value
    else:
        return "not_comparable"
    if not isinstance(other_value, datetime):
        return "not_comparable"
    if other_kind == "naive" and other_value.time().isoformat() == "00:00:00":
        return "equal" if other_value.date() == date_side else "different"
    if (
        other_kind == "aware"
        and other_value.utcoffset() is not None
        and other_value.hour == 0
        and other_value.minute == 0
        and other_value.second == 0
        and other_value.date() == date_side
    ):
        return "equal"
    return "not_comparable"


def enum_differences(source_values: set[str], target_labels: set[str]) -> list[str]:
    """Source strings that are not an accepted PostgreSQL label. Case-sensitive."""
    return sorted(value for value in source_values if value not in target_labels)


def type_pair_status(sqlite_type: str, postgres_type: str) -> str:
    """``compatible`` or ``review``. No value is converted here."""
    left = (sqlite_type or "").upper()
    right = (postgres_type or "").lower()
    if "INT" in left and right in {"smallint", "integer", "bigint"}:
        return "compatible"
    if left in {"BOOLEAN", "BOOL"} and right == "boolean":
        return "compatible"
    if any(token in left for token in ("CHAR", "CLOB", "TEXT", "VARCHAR", "DATETIME", "TIMESTAMP", "DATE")) and right in {
        "text",
        "character varying",
        "uuid",
        "json",
        "jsonb",
        "date",
        "timestamp without time zone",
        "timestamp with time zone",
    }:
        return "compatible"
    if any(token in left for token in ("REAL", "FLOA", "DOUB")) and "double" in right:
        return "review"
    if any(token in left for token in ("NUMERIC", "DECIMAL")) and right in {"numeric", "decimal"}:
        return "compatible"
    if "BLOB" in left and right == "bytea":
        return "compatible"
    if not left and right:
        return "review"
    return "review"
