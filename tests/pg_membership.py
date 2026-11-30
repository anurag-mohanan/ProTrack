"""Seed one membership user with the migration role.

The application role cannot create the first user in a tenant, because that
insert needs a tenant bind and the bind now requires a user. Tests use the
migration role for this setup only. Assertions stay on ``protrack_app``.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import create_engine, text


def seed_member(migrator_url: str, tenant_id: UUID, email: str) -> UUID:
    engine = create_engine(migrator_url)
    user_id = uuid.uuid4()
    try:
        with engine.begin() as connection:
            role_id = connection.execute(text("SELECT id FROM roles LIMIT 1")).scalar()
            if role_id is None:
                role_id = uuid.uuid4()
                connection.execute(
                    text(
                        "INSERT INTO roles (id, name, rank, is_active) "
                        "VALUES (:id, :name, 0, true)"
                    ),
                    {"id": role_id, "name": f"phase10-{role_id.hex[:8]}"},
                )
            columns = connection.execute(
                text(
                    """
                    SELECT column_name, data_type, udt_name
                    FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = 'users'
                    ORDER BY ordinal_position
                    """
                )
            ).all()
            payload: dict[str, object] = {}
            for name, data_type, udt_name in columns:
                if name == "id":
                    payload[name] = user_id
                elif name == "tenant_id":
                    payload[name] = tenant_id
                elif name == "role_id":
                    payload[name] = role_id
                elif name == "email":
                    payload[name] = email
                elif name == "password_hash":
                    payload[name] = "not-a-login"
                elif name in {"first_name", "last_name"}:
                    payload[name] = "Phase"
                elif name == "is_active":
                    payload[name] = True
                elif data_type == "boolean":
                    payload[name] = False
                elif data_type in {"integer", "bigint", "smallint"}:
                    payload[name] = 0
                elif data_type == "numeric":
                    payload[name] = 0
                elif data_type.startswith("timestamp"):
                    payload[name] = datetime.now(UTC)
                elif data_type == "date":
                    payload[name] = datetime.now(UTC).date()
                elif data_type == "USER-DEFINED":
                    label = connection.execute(
                        text(
                            """
                            SELECT e.enumlabel
                            FROM pg_enum e
                            JOIN pg_type t ON t.oid = e.enumtypid
                            WHERE t.typname = :name
                            ORDER BY e.enumsortorder
                            LIMIT 1
                            """
                        ),
                        {"name": udt_name},
                    ).scalar()
                    payload[name] = label
                elif data_type in {"character varying", "text"}:
                    payload[name] = "phase10"
                else:
                    payload[name] = None
            names = [name for name, _data_type, _udt in columns if payload.get(name) is not None or name in payload]
            # Keep every column we set, including explicit false and zero.
            names = [name for name, _data_type, _udt in columns if name in payload and payload[name] is not None]
            statement = (
                f"INSERT INTO users ({', '.join(names)}) "
                f"VALUES ({', '.join(':' + name for name in names)})"
            )
            connection.execute(text(statement), {name: payload[name] for name in names})
        return user_id
    finally:
        engine.dispose()
