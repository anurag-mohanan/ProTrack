"""Datetime, enum, decimal, and column-type comparison rules."""

from datetime import date, datetime, timezone
from decimal import Decimal

from app.migration.sqlite_to_pg.errors import failure_record
from app.migration.sqlite_to_pg.types import (
    decimals_equal,
    enum_differences,
    temporals_equal,
    type_pair_status,
)


def test_decimals_reject_floats_and_keep_scale():
    assert decimals_equal("1234.5600", Decimal("1234.5600"))
    assert decimals_equal(Decimal("10.10"), "10.10")
    assert not decimals_equal(1.1, "1.1")


def test_naive_and_aware_timestamps_are_not_treated_as_equal():
    naive = "2026-01-02 03:04:05"
    aware = "2026-01-02T03:04:05+00:00"
    assert temporals_equal(naive, naive.replace(" ", "T")) == "equal"
    assert temporals_equal(naive, aware) == "not_comparable"
    assert temporals_equal(aware, datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)) == "equal"
    assert temporals_equal("2026-01-02", date(2026, 1, 2)) == "equal"
    assert temporals_equal("2026-01-02", "2026-01-02 00:00:00") == "equal"
    assert temporals_equal("not-a-date", "2026-01-02") == "not_comparable"


def test_enum_comparison_is_case_sensitive():
    assert enum_differences({"open", "Closed"}, {"open", "closed"}) == ["Closed"]


def test_uuid_bytes_use_rfc_order_and_other_lengths_are_rejected():
    from uuid import UUID

    from app.migration.sqlite_to_pg.loader import _adapt

    value = UUID("12345678-1234-5678-1234-567812345678")
    assert _adapt(value.bytes, "uuid") == str(value)
    assert _adapt(value.hex, "uuid") == str(value)
    assert _adapt(str(value), "uuid") == str(value)
    try:
        _adapt(b"\x00\x01", "uuid")
    except ValueError as exc:
        assert "16" in str(exc)
    else:
        raise AssertionError("short uuid blob must be rejected")


def test_sqlite_text_uuid_is_a_documented_compatible_pair():
    assert type_pair_status("TEXT", "uuid") == "compatible"
    assert type_pair_status("NUMERIC", "numeric") == "compatible"
    assert type_pair_status("REAL", "double precision") == "review"


def test_migration_failure_record_omits_exception_text():
    secret = "postgresql://protrack_app:super-secret@db/protrack password=hunter2"
    try:
        raise RuntimeError(secret)
    except RuntimeError as exc:
        record = failure_record(exc, table="users", stage="insert", record_id="abc")
    assert secret not in str(record)
    assert "super-secret" not in str(record)
    assert record["category"] == "database_error"
    assert record["target_partial"] is True
    assert record["table"] == "users"
