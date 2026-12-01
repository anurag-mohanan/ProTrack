"""The Phase 4 helper must not open a database unless explicitly opted in."""

from __future__ import annotations

import pytest

import tests.pg_phase4_support as support


def _forbid_connection(*_args, **_kwargs):
    raise AssertionError("database connection was attempted")


def test_missing_flag_does_not_connect(monkeypatch):
    monkeypatch.delenv("PROTRACK_PHASE4", raising=False)
    monkeypatch.setattr(support, "create_engine", _forbid_connection)
    with pytest.raises(RuntimeError, match="migrate-lab"):
        support.ensure_phase4_database()


def test_inherited_flag_does_not_connect(monkeypatch):
    monkeypatch.setenv("PROTRACK_PHASE4", "1")
    monkeypatch.setattr(support, "create_engine", _forbid_connection)
    with pytest.raises(RuntimeError, match="migrate-lab"):
        support.ensure_phase4_database()


def test_opt_in_still_refuses_a_remote_host(monkeypatch):
    monkeypatch.setenv("PROTRACK_PHASE4", "migrate-lab")
    monkeypatch.setattr(
        support,
        "BOOTSTRAP",
        "postgresql+psycopg2://user:secret@example.invalid:5432/postgres",
    )
    monkeypatch.setattr(support, "create_engine", _forbid_connection)
    with pytest.raises(RuntimeError, match="non-loopback"):
        support.ensure_phase4_database()


def test_opt_in_refuses_a_database_outside_the_allowlist(monkeypatch):
    monkeypatch.setenv("PROTRACK_PHASE4", "migrate-lab")
    monkeypatch.setattr(
        support,
        "APP_URL",
        "postgresql+psycopg2://protrack_app:secret@127.0.0.1:54329/protrack",
    )
    monkeypatch.setattr(support, "create_engine", _forbid_connection)
    with pytest.raises(RuntimeError, match="allowlist"):
        support.ensure_phase4_database()
