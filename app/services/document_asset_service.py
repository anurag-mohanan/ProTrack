"""Document asset storage — local backend with S3-ready keys (R4 DMS metadata)."""

from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import config as app_config
from app.core.uploads import enforce_upload_size
from app.db.tenant_filter import require_tenant_id
from app.models.enterprise import DocumentAsset
from app.models.models import User

_SEGMENT = re.compile(r"^[a-z0-9][a-z0-9_-]{0,40}$")
_FILENAME = re.compile(r"[^A-Za-z0-9._-]")


def _documents_root() -> Path:
    root = Path(getattr(app_config, "UPLOAD_DIR", Path("uploads"))) / "documents"
    root.mkdir(parents=True, exist_ok=True)
    return root


def safe_entity_type(entity_type: str) -> str:
    cleaned = entity_type.strip().lower()
    if not _SEGMENT.fullmatch(cleaned):
        raise ValueError("Unsupported document type")
    return cleaned


def safe_filename(filename: str) -> str:
    cleaned = _FILENAME.sub("_", Path(filename).name).strip("._")[:120]
    return cleaned or "upload.bin"


def tenant_storage_key(
    tenant_id: UUID,
    entity_type: str,
    entity_id: UUID,
    asset_id: UUID,
    filename: str,
) -> str:
    return (
        f"tenants/{tenant_id}/{safe_entity_type(entity_type)}/"
        f"{entity_id}/{asset_id}_{safe_filename(filename)}"
    )


def store_document(
    db: Session,
    *,
    entity_type: str,
    entity_id: UUID,
    filename: str,
    content: bytes,
    content_type: str | None,
    uploaded_by: User | None,
    title: str | None = None,
    notes: str | None = None,
) -> DocumentAsset:
    enforce_upload_size(content)
    tenant_id = require_tenant_id()
    if uploaded_by is not None and uploaded_by.tenant_id != tenant_id:
        raise ValueError("Upload tenant does not match the signed-in user")
    asset_id = uuid.uuid4()
    storage_key = tenant_storage_key(
        tenant_id, entity_type, entity_id, asset_id, filename
    )
    target = _contained_path(storage_key, tenant_id)
    if target is None:
        raise ValueError("Document path was rejected")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    checksum = hashlib.sha256(content).hexdigest()

    row = DocumentAsset(
        id=asset_id,
        entity_type=safe_entity_type(entity_type),
        entity_id=entity_id,
        title=title or safe_filename(filename),
        filename=safe_filename(filename),
        content_type=content_type,
        size_bytes=len(content),
        storage_backend="local",
        storage_key=storage_key,
        checksum=checksum,
        uploaded_by_id=uploaded_by.id if uploaded_by else None,
        notes=notes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_documents(
    db: Session,
    *,
    entity_type: str | None = None,
    entity_id: UUID | None = None,
) -> list[DocumentAsset]:
    stmt = select(DocumentAsset).order_by(DocumentAsset.created_at.desc())
    if entity_type:
        stmt = stmt.where(DocumentAsset.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(DocumentAsset.entity_id == entity_id)
    return list(db.scalars(stmt.limit(200)).all())


def _contained_path(storage_key: str, tenant_id: UUID | None) -> Path | None:
    key = storage_key.replace("\\", "/")
    if not key or key.startswith("/") or ".." in Path(key).parts:
        return None
    root = _documents_root().resolve()
    path = (root / key).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None
    if key.startswith("tenants/"):
        if tenant_id is None:
            return None
        tenant_root = (root / "tenants" / str(tenant_id)).resolve()
        try:
            path.relative_to(tenant_root)
        except ValueError:
            return None
    return path


def resolve_local_path(asset: DocumentAsset) -> Path | None:
    if asset.storage_backend != "local":
        return None
    path = _contained_path(asset.storage_key, asset.tenant_id)
    if path is None or not path.is_file():
        return None
    return path
