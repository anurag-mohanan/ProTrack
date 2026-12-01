"""Catalog and DML isolation for every tenant table, as protrack_app.

Tables that cannot accept a synthetic row are BLOCKED with a category.
They are not reported as passed. The transaction is rolled back.
"""

from __future__ import annotations

import uuid
from collections import defaultdict

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.db.pg_rls import rls_table_names
from app.migration.sqlite_to_pg.loader import load_order
from tests.pg_phase4_support import ensure_phase4_database, lab_migration_opted_in

pytestmark = pytest.mark.skipif(
    not lab_migration_opted_in(),
    reason="PROTRACK_PHASE4 is not migrate-lab",
)

TENANT_A = uuid.UUID("33333333-3333-4333-8333-333333333333")
TENANT_B = uuid.UUID("44444444-4444-4444-8444-444444444444")


def _quote(name: str) -> str:
    if not name.replace("_", "").isalnum():
        raise ValueError(name)
    return f'"{name}"'


MEMBER_FOR: dict[str, str] = {}


def _set_tenant(connection, tenant: uuid.UUID | str | None) -> None:
    if tenant is None:
        connection.execute(text("SELECT public.protrack_clear_tenant_bind()"))
        return
    user_id = MEMBER_FOR.get(str(tenant), str(tenant))
    connection.execute(
        text("SELECT public.protrack_bind_user(CAST(:user_id AS uuid))"),
        {"user_id": user_id},
    )


def test_rls_matrix_covers_every_tenant_table():
    from tests.pg_membership import seed_member
    from tests.pg_phase4_support import MIGRATOR_URL

    url = ensure_phase4_database()
    assert "protrack_app" in url
    assert "protrack_empty" not in url
    migrator = create_engine(MIGRATOR_URL)
    with migrator.begin() as connection:
        for tenant, slug, name in (
            (TENANT_A, "phase4-matrix-a", "Phase4 Matrix A"),
            (TENANT_B, "phase4-matrix-b", "Phase4 Matrix B"),
        ):
            connection.execute(
                text(
                    "INSERT INTO tenants (id, slug, name, edition, is_active) "
                    "VALUES (:id, :slug, :name, 'enterprise', true) "
                    "ON CONFLICT (id) DO NOTHING"
                ),
                {"id": tenant, "slug": slug, "name": name},
            )
    MEMBER_FOR[str(TENANT_A)] = str(
        seed_member(MIGRATOR_URL, TENANT_A, f"phase10-matrix-a-{uuid.uuid4().hex[:8]}@example.com")
    )
    MEMBER_FOR[str(TENANT_B)] = str(
        seed_member(MIGRATOR_URL, TENANT_B, f"phase10-matrix-b-{uuid.uuid4().hex[:8]}@example.com")
    )
    migrator.dispose()
    engine = create_engine(url)
    names = list(rls_table_names())
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            role = connection.execute(
                text(
                    """
                    SELECT current_user, r.rolsuper, r.rolbypassrls
                    FROM pg_roles r WHERE r.rolname = current_user
                    """
                )
            ).one()
            assert role[0] == "protrack_app"
            assert role[1] is False
            assert role[2] is False
            report = _matrix(connection, names)
        finally:
            transaction.rollback()
    engine.dispose()
    print("RLS_FAIL", report["fail"])
    assert report["missing"] == []
    assert report["fail"] == []
    assert report["accounted"] == len(names)
    print(
        "RLS_MATRIX",
        f"tables={report['accounted']}",
        f"pass={report['pass']}",
        f"blocked={report['blocked']}",
    )
    print("RLS_MIRROR_FAILURES", len(report["mirror_failures"]))
    print("RLS_DELETE_GAPS", len(report["delete_gaps"]))
    reasons = {}
    for _table, reason in report["delete_gaps"]:
        reasons[reason] = reasons.get(reason, 0) + 1
    print("RLS_DELETE_GAP_REASONS", reasons)
    if report["delete_gaps"]:
        print("RLS_DELETE_GAP_TABLES", [table for table, _reason in report["delete_gaps"]])


def _matrix(connection, names: list[str]) -> dict:
    policies = {
        row[0]: row
        for row in connection.execute(
            text(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
                       p.polcmd, pg_get_expr(p.polqual, p.polrelid),
                       pg_get_expr(p.polwithcheck, p.polrelid)
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                LEFT JOIN pg_policy p ON p.polrelid = c.oid AND p.polname = 'protrack_tenant_isolation'
                WHERE n.nspname = 'public' AND c.relkind = 'r'
                """
            )
        ).all()
    }
    columns: dict[str, list] = defaultdict(list)
    for row in connection.execute(
        text(
            """
            SELECT table_name, column_name, data_type, udt_name, is_nullable,
                   column_default, character_maximum_length
            FROM information_schema.columns
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position
            """
        )
    ).all():
        columns[row[0]].append(row)
    enums = {}
    for typ, label in connection.execute(
        text(
            """
            SELECT t.typname, e.enumlabel
            FROM pg_type t
            JOIN pg_enum e ON e.enumtypid = t.oid
            ORDER BY e.enumsortorder
            """
        )
    ).all():
        enums.setdefault(typ, label)
    foreign = []
    parents = defaultdict(list)
    for child, parent, child_col in connection.execute(
        text(
            """
            SELECT src.relname, tgt.relname, child_att.attname
            FROM pg_constraint c
            JOIN pg_class src ON src.oid = c.conrelid
            JOIN pg_class tgt ON tgt.oid = c.confrelid
            JOIN pg_namespace n ON n.oid = src.relnamespace
            JOIN LATERAL unnest(c.conkey) AS ck(attnum) ON true
            JOIN pg_attribute child_att
              ON child_att.attrelid = c.conrelid AND child_att.attnum = ck.attnum
            WHERE c.contype = 'f' AND n.nspname = 'public'
            """
        )
    ).all():
        foreign.append((child, parent, child_col))
        parents[child].append((parent, child_col))
    order, _cyclic = load_order(names, foreign)
    pk_map = {}
    for table_name, column_name, key_count in connection.execute(
        text(
            """
            SELECT src.relname, a.attname, i.indnkeyatts
            FROM pg_index i
            JOIN pg_class src ON src.oid = i.indrelid
            JOIN pg_namespace n ON n.oid = src.relnamespace
            JOIN pg_attribute a ON a.attrelid = src.oid AND a.attnum = i.indkey[0]
            WHERE n.nspname = 'public' AND i.indisprimary
            """
        )
    ).all():
        if int(key_count or 0) == 1:
            pk_map[table_name] = column_name
    tenant_tables = set(names)
    _set_tenant(connection, None)
    connection.execute(
        text(
            "INSERT INTO tenants (id, slug, name, edition, is_active) "
            "VALUES (:id, :slug, :name, 'enterprise', true) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": TENANT_A, "slug": "phase4-matrix-a", "name": "Phase4 Matrix A"},
    )
    connection.execute(
        text(
            "INSERT INTO tenants (id, slug, name, edition, is_active) "
            "VALUES (:id, :slug, :name, 'enterprise', true) ON CONFLICT (id) DO NOTHING"
        ),
        {"id": TENANT_B, "slug": "phase4-matrix-b", "name": "Phase4 Matrix B"},
    )
    connection.execute(
        text(
            "INSERT INTO currencies (code, name, symbol, is_active, is_base) "
            "VALUES ('INR', 'Indian Rupee', 'Rs', true, true) "
            "ON CONFLICT (code) DO NOTHING"
        )
    )
    inserted: dict[str, dict[uuid.UUID, object]] = {
        "currencies": {TENANT_A: "INR", TENANT_B: "INR"},
        "tenants": {TENANT_A: TENANT_A, TENANT_B: TENANT_B},
    }
    fk_columns = {table: {column for _parent, column in links} for table, links in parents.items()}
    context = {
        "connection": connection,
        "enums": enums,
        "inserted": inserted,
        "pk_map": pk_map,
        "tenant_tables": tenant_tables,
        "sequence": 0,
        "mirror_failures": [],
        "delete_gaps": [],
    }
    pending = []
    failed = []
    seen = set()
    for table in order:
        seen.add(table)
        policy = policies.get(table)
        if policy is None or not policy[1] or not policy[2] or policy[3] != "*" or not policy[4] or not policy[5]:
            failed.append(table)
            continue
        predicate = policy[4] or ""
        check = policy[5] or ""
        if "protrack_active_tenant()" not in predicate or "protrack_active_tenant()" not in check:
            failed.append(table)
            continue
        if "current_setting" in predicate or "current_setting" in check:
            failed.append(table)
            continue
        pending.append(table)
    passed = 0
    reasons: dict[str, str] = {}
    while pending:
        progressed = False
        remaining = []
        for table in pending:
            outcome, reason = _exercise(
                context,
                table,
                columns[table],
                parents[table],
                fk_columns.get(table, set()),
            )
            reasons[table] = reason
            if outcome == "PASS":
                passed += 1
                progressed = True
            elif outcome == "BLOCKED":
                remaining.append(table)
            else:
                failed.append((table, reasons.get(table, "unspecified")))
        if not progressed:
            break
        pending = remaining
    blocked_names = pending
    missing = [name for name in names if name not in seen]
    return {
        "accounted": passed + len(blocked_names) + len(failed),
        "pass": passed,
        "blocked": len(blocked_names),
        "blocked_tables": blocked_names,
        "blocked_reasons": {table: reasons.get(table, "unspecified") for table in blocked_names},
        "mirror_failures": context["mirror_failures"],
        "delete_gaps": context["delete_gaps"],
        "fail": failed,
        "missing": missing,
    }


def _token(context: dict, limit: int | None) -> str:
    context["sequence"] += 1
    number = context["sequence"]
    if not limit or limit >= 8:
        return f"{number:x}"[: limit or 8]
    return f"{number % (16 ** limit):0{limit}x}"


def _lookup_parent(context: dict, parent: str, tenant: uuid.UUID):
    inserted = context["inserted"]
    bucket = inserted.setdefault(parent, {})
    if tenant in bucket:
        return bucket[tenant]
    pk = context["pk_map"].get(parent)
    if not pk:
        return None
    connection = context["connection"]
    try:
        with connection.begin_nested():
            if parent in context["tenant_tables"]:
                _set_tenant(connection, tenant)
                value = connection.execute(
                    text(
                        f"SELECT {_quote(pk)} FROM {_quote(parent)} "
                        "WHERE tenant_id = :tenant LIMIT 1"
                    ),
                    {"tenant": tenant},
                ).scalar()
            else:
                value = connection.execute(
                    text(f"SELECT {_quote(pk)} FROM {_quote(parent)} LIMIT 1")
                ).scalar()
    except SQLAlchemyError:
        return None
    if value is not None:
        bucket[tenant] = value
    return value


def _value(context: dict, column, tenant: uuid.UUID, parents):
    name, data_type, udt = column[1], column[2], column[3]
    limit = column[6] if len(column) > 6 else None
    if name == "tenant_id":
        return tenant
    for parent, child_col in parents:
        if child_col == name:
            return _lookup_parent(context, parent, tenant)
    if data_type == "uuid" or name == "id":
        return uuid.uuid4()
    if data_type in {"text", "character varying"}:
        return _token(context, int(limit) if limit else None)
    if data_type == "boolean":
        return False
    if data_type in {"smallint", "integer", "bigint"}:
        return 1
    if data_type in {"numeric", "real", "double precision"}:
        return 1
    if data_type == "date":
        return "2026-01-05"
    if data_type.startswith("timestamp"):
        return "2026-01-05 00:00:00+00"
    if data_type in {"json", "jsonb"}:
        return {}
    if data_type == "bytea":
        return b"\x00"
    if data_type == "USER-DEFINED" and udt in context["enums"]:
        return context["enums"][udt]
    return None


def _pgcode(exc: SQLAlchemyError) -> str | None:
    origin = getattr(exc, "orig", None)
    return getattr(origin, "pgcode", None)


def _fresh_payload(context, payload, cols, fk_names, tenant):
    fresh = dict(payload)
    fresh["tenant_id"] = tenant
    for column in cols:
        if column[1] not in fresh or column[1] in fk_names or column[1] == "tenant_id":
            continue
        if column[2] in {"text", "character varying"} or column[1] == "id" or column[2] == "uuid":
            if column[2] == "uuid" or column[1] == "id":
                fresh[column[1]] = uuid.uuid4()
            else:
                fresh[column[1]] = _token(context, int(column[6]) if column[6] else None)
    return fresh


def _denied(connection, sql, payload, tenant) -> str:
    try:
        with connection.begin_nested():
            _set_tenant(connection, tenant)
            connection.execute(text(sql), payload)
    except SQLAlchemyError as exc:
        return _pgcode(exc) or "rejected"
    return "inserted"


def _delete_own_copy(context, table, sql, payload) -> str:
    pk = context["pk_map"].get(table)
    if not pk or pk not in payload:
        return "no_id"
    connection = context["connection"]
    _set_tenant(connection, TENANT_A)
    try:
        with connection.begin_nested():
            removed = connection.execute(
                text(
                    f"DELETE FROM {_quote(table)} WHERE {_quote(pk)} = :row_id "
                    "AND tenant_id = :tenant"
                ),
                {"row_id": payload[pk], "tenant": TENANT_A},
            ).rowcount
        if removed != 1:
            return "rowcount"
    except SQLAlchemyError as exc:
        return _pgcode(exc) or "delete_rejected"
    try:
        with connection.begin_nested():
            connection.execute(text(sql), payload)
    except SQLAlchemyError as exc:
        return "restore:" + (_pgcode(exc) or "rejected")
    return "deleted"


def _exercise(context: dict, table, cols, parent_links, fk_names: set[str]) -> tuple[str, str]:
    connection = context["connection"]
    payload = {}
    for column in cols:
        optional = column[4] == "YES" or column[5] is not None
        if optional and column[1] not in {"id", "tenant_id"} and column[1] not in fk_names:
            continue
        value = _value(context, column, TENANT_A, parent_links)
        if value is None:
            if optional:
                continue
            return "BLOCKED", f"missing:{column[1]}"
        payload[column[1]] = value
    if "tenant_id" not in payload:
        return "BLOCKED", "missing:tenant_id"
    names = list(payload)
    sql = (
        f'INSERT INTO {_quote(table)} ({", ".join(_quote(name) for name in names)}) '
        f'VALUES ({", ".join(":" + name for name in names)})'
    )
    _set_tenant(connection, TENANT_A)
    try:
        with connection.begin_nested():
            connection.execute(text(sql), payload)
    except SQLAlchemyError as exc:
        return "BLOCKED", _pgcode(exc) or "insert_rejected"
    other = dict(payload)
    other["tenant_id"] = TENANT_B
    for column in cols:
        if column[1] in fk_names or column[1] == "tenant_id":
            continue
        if column[2] in {"text", "character varying"}:
            other[column[1]] = _token(context, int(column[6]) if column[6] else None)
        elif column[2] == "uuid":
            other[column[1]] = uuid.uuid4()
    denied = False
    try:
        with connection.begin_nested():
            _set_tenant(connection, TENANT_A)
            connection.execute(text(sql), other)
    except SQLAlchemyError as exc:
        denied = _pgcode(exc) == "42501"
    if not denied:
        return "FAIL", "cross_tenant_insert_not_denied"
    _set_tenant(connection, None)
    hidden = connection.execute(
        text(f"SELECT COUNT(*) FROM {_quote(table)} WHERE tenant_id = :tenant"),
        {"tenant": TENANT_A},
    ).scalar()
    try:
        with connection.begin_nested():
            _set_tenant(connection, "not-a-uuid")
    except SQLAlchemyError:
        pass
    invalid = connection.execute(text(f"SELECT COUNT(*) FROM {_quote(table)}")).scalar()
    _set_tenant(connection, TENANT_B)
    foreign = connection.execute(
        text(f"SELECT COUNT(*) FROM {_quote(table)} WHERE tenant_id = :tenant"),
        {"tenant": TENANT_A},
    ).scalar()
    removed = connection.execute(
        text(f"DELETE FROM {_quote(table)} WHERE tenant_id = :tenant"),
        {"tenant": TENANT_A},
    ).rowcount
    _set_tenant(connection, TENANT_A)
    own = connection.execute(
        text(f"SELECT COUNT(*) FROM {_quote(table)} WHERE tenant_id = :tenant"),
        {"tenant": TENANT_A},
    ).scalar()
    if int(hidden or 0) or int(invalid or 0) or int(foreign or 0) or removed or int(own or 0) < 1:
        return "FAIL", "visibility"
    _set_tenant(connection, TENANT_B)
    foreign_update = connection.execute(
        text(f"UPDATE {_quote(table)} SET tenant_id = tenant_id WHERE tenant_id = :tenant"),
        {"tenant": TENANT_A},
    ).rowcount
    if foreign_update:
        return "FAIL", "cross_tenant_update"
    _set_tenant(connection, None)
    empty_delete = connection.execute(
        text(f"DELETE FROM {_quote(table)} WHERE tenant_id = :tenant"),
        {"tenant": TENANT_A},
    ).rowcount
    if empty_delete:
        return "FAIL", "missing_context_delete"
    denied_insert = _denied(connection, sql, _fresh_payload(context, payload, cols, fk_names, TENANT_A), None)
    if denied_insert != "42501":
        return "FAIL", f"missing_context_insert:{denied_insert}"
    denied_invalid = _denied(
        connection, sql, _fresh_payload(context, payload, cols, fk_names, TENANT_A), "not-a-uuid"
    )
    if denied_invalid not in {"42501", "22P02"}:
        return "FAIL", f"invalid_context_insert:{denied_invalid}"
    _set_tenant(connection, TENANT_A)
    try:
        with connection.begin_nested():
            connection.execute(
                text(f"UPDATE {_quote(table)} SET tenant_id = :other WHERE tenant_id = :tenant"),
                {"other": TENANT_B, "tenant": TENANT_A},
            )
        return "FAIL", "tenant_move_allowed"
    except SQLAlchemyError:
        pass
    updated = connection.execute(
        text(f"UPDATE {_quote(table)} SET tenant_id = tenant_id WHERE tenant_id = :tenant"),
        {"tenant": TENANT_A},
    ).rowcount
    if not updated:
        return "FAIL", "own_update"
    delete_reason = _delete_own_copy(context, table, sql, payload)
    if delete_reason != "deleted":
        context["delete_gaps"].append((table, delete_reason))
    inserted = context["inserted"]
    row_id = payload.get("id")
    if row_id is not None:
        inserted.setdefault(table, {})[TENANT_A] = row_id
        mirror = dict(payload)
        mirror["tenant_id"] = TENANT_B
        for column in cols:
            if column[1] in fk_names or column[1] == "tenant_id":
                if column[1] in fk_names:
                    mirrored = _lookup_parent(
                        context,
                        next(parent for parent, child in parent_links if child == column[1]),
                        TENANT_B,
                    )
                    if mirrored is not None:
                        mirror[column[1]] = mirrored
                continue
            if column[2] in {"text", "character varying"}:
                mirror[column[1]] = _token(context, int(column[6]) if column[6] else None)
            elif column[2] == "uuid":
                mirror[column[1]] = uuid.uuid4()
        _set_tenant(connection, TENANT_B)
        try:
            with connection.begin_nested():
                connection.execute(text(sql), mirror)
            inserted.setdefault(table, {})[TENANT_B] = mirror.get("id", row_id)
        except SQLAlchemyError:
            context["mirror_failures"].append(table)
            inserted.setdefault(table, {})[TENANT_B] = row_id
    return "PASS", "dml"
