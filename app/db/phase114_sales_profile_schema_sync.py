"""Phase 114 — sales profile tables. Does not alter customers, projects or quotes."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


def _sqlite_has_table(connection, table_name: str) -> bool:
    row = connection.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name=:n"),
        {"n": table_name},
    ).fetchone()
    return row is not None


def _lookup_ddl_sqlite(table: str, unique_name: str) -> str:
    return f"""
        CREATE TABLE {table} (
            id CHAR(36) NOT NULL PRIMARY KEY,
            tenant_id CHAR(36) NOT NULL,
            code VARCHAR(50) NOT NULL,
            name VARCHAR(120) NOT NULL,
            description TEXT,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME,
            updated_at DATETIME,
            CONSTRAINT {unique_name} UNIQUE (tenant_id, code)
        )
    """


def _lookup_ddl_pg(table: str, unique_name: str) -> str:
    return f"""
        CREATE TABLE IF NOT EXISTS {table} (
            id UUID PRIMARY KEY,
            tenant_id UUID NOT NULL,
            code VARCHAR(50) NOT NULL,
            name VARCHAR(120) NOT NULL,
            description TEXT,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMP,
            updated_at TIMESTAMP,
            CONSTRAINT {unique_name} UNIQUE (tenant_id, code)
        )
    """


def ensure_phase114_sales_profile_foundation(engine: Engine) -> None:
    """Create sales lookup and profile tables. Never writes a customer row."""
    dialect = engine.dialect.name
    with engine.begin() as connection:
        if dialect == "sqlite":
            specs = (
                ("sales_account_types", "uq_sales_account_types_tenant_code"),
                ("sales_relationship_statuses", "uq_sales_relationship_statuses_tenant_code"),
                ("sales_priorities", "uq_sales_priorities_tenant_code"),
            )
            for table, unique_name in specs:
                if not _sqlite_has_table(connection, table):
                    connection.execute(text(_lookup_ddl_sqlite(table, unique_name)))
            if not _sqlite_has_table(connection, "customer_sales_profiles"):
                connection.execute(
                    text(
                        """
                        CREATE TABLE customer_sales_profiles (
                            customer_id CHAR(36) NOT NULL PRIMARY KEY,
                            tenant_id CHAR(36) NOT NULL,
                            account_type_id CHAR(36),
                            relationship_status_id CHAR(36),
                            priority_id CHAR(36),
                            owner_user_id CHAR(36),
                            notes TEXT,
                            created_by_id CHAR(36),
                            updated_by_id CHAR(36),
                            created_at DATETIME,
                            updated_at DATETIME,
                            FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE,
                            FOREIGN KEY(account_type_id) REFERENCES sales_account_types(id),
                            FOREIGN KEY(relationship_status_id)
                                REFERENCES sales_relationship_statuses(id),
                            FOREIGN KEY(priority_id) REFERENCES sales_priorities(id),
                            FOREIGN KEY(owner_user_id) REFERENCES users(id),
                            FOREIGN KEY(created_by_id) REFERENCES users(id),
                            FOREIGN KEY(updated_by_id) REFERENCES users(id)
                        )
                        """
                    )
                )
        else:
            specs = (
                ("sales_account_types", "uq_sales_account_types_tenant_code"),
                ("sales_relationship_statuses", "uq_sales_relationship_statuses_tenant_code"),
                ("sales_priorities", "uq_sales_priorities_tenant_code"),
            )
            for table, unique_name in specs:
                connection.execute(text(_lookup_ddl_pg(table, unique_name)))
            connection.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS customer_sales_profiles (
                        customer_id UUID PRIMARY KEY REFERENCES customers(id) ON DELETE CASCADE,
                        tenant_id UUID NOT NULL,
                        account_type_id UUID REFERENCES sales_account_types(id),
                        relationship_status_id UUID REFERENCES sales_relationship_statuses(id),
                        priority_id UUID REFERENCES sales_priorities(id),
                        owner_user_id UUID REFERENCES users(id),
                        notes TEXT,
                        created_by_id UUID REFERENCES users(id),
                        updated_by_id UUID REFERENCES users(id),
                        created_at TIMESTAMP,
                        updated_at TIMESTAMP
                    )
                    """
                )
            )

    from app.services.sales_profile_service import ensure_sales_lookups

    with Session(engine) as session:
        ensure_sales_lookups(session)
        session.commit()
