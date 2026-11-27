"""Tenant directories for stored documents. No database is required."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest

from app.core import config as app_config
from app.services.document_asset_service import (
    resolve_local_path,
    tenant_storage_key,
)


def test_new_files_stay_in_the_tenant_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(app_config, "UPLOAD_DIR", tmp_path)
    tenant = uuid.uuid4()
    other = uuid.uuid4()
    asset_id = uuid.uuid4()
    entity_id = uuid.uuid4()
    key = tenant_storage_key(tenant, "Project", entity_id, asset_id, r"..\..\secret.txt")
    assert key.startswith(f"tenants/{tenant}/project/")
    assert ".." not in key
    path = tmp_path / "documents" / key
    path.parent.mkdir(parents=True)
    path.write_bytes(b"synthetic")
    asset = SimpleNamespace(storage_backend="local", storage_key=key, tenant_id=tenant)
    assert resolve_local_path(asset) == path.resolve()
    foreign = SimpleNamespace(storage_backend="local", storage_key=key, tenant_id=other)
    assert resolve_local_path(foreign) is None


def test_path_escape_and_other_tenant_keys_are_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(app_config, "UPLOAD_DIR", tmp_path)
    tenant = uuid.uuid4()
    other = uuid.uuid4()
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"no")
    escaped = SimpleNamespace(
        storage_backend="local",
        storage_key="../../outside.txt",
        tenant_id=tenant,
    )
    assert resolve_local_path(escaped) is None
    planted = tmp_path / "documents" / "tenants" / str(other) / "note.txt"
    planted.parent.mkdir(parents=True)
    planted.write_bytes(b"other")
    crossed = SimpleNamespace(
        storage_backend="local",
        storage_key=f"tenants/{other}/note.txt",
        tenant_id=tenant,
    )
    assert resolve_local_path(crossed) is None
    with pytest.raises(ValueError):
        tenant_storage_key(tenant, "../tenants", uuid.uuid4(), uuid.uuid4(), "a.txt")
