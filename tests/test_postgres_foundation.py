"""PostgreSQL foundation checks that do not need a database server."""

import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from app.db.import_models import import_all_models
from app.db.pg_rls import tenant_isolation_predicate
from app.db.schema_guard import ALEMBIC_HEAD, uses_startup_schema_sync
from app.models.commercial import PROSOHM_TENANT_ID


def test_model_metadata_creates_on_sqlite_memory():
    import_all_models()
    from app.db.base import Base

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    assert "rp_shifts" in Base.metadata.tables
    assert "projects" in Base.metadata.tables
    engine.dispose()


def test_rls_policy_has_no_bypass_and_no_hardcoded_tenant():
    predicate = tenant_isolation_predicate()
    assert "bypass" not in predicate.lower()
    assert str(PROSOHM_TENANT_ID) not in predicate
    assert "protrack_active_tenant" in predicate
    assert "current_setting" not in predicate


def test_baseline_downgrade_is_refused():
    path = Path("alembic/versions/001_r1_baseline.py")
    spec = importlib.util.spec_from_file_location("baseline_revision", path)
    assert spec is not None and spec.loader is not None
    revision = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(revision)
    assert revision.revision == "001_r1_baseline"
    assert ALEMBIC_HEAD == "006_operational_evidence"
    with pytest.raises(RuntimeError, match="irreversible"):
        revision.downgrade()


def test_sqlite_keeps_startup_schema_sync():
    engine = create_engine("sqlite://")
    assert uses_startup_schema_sync(engine) is True
    engine.dispose()
