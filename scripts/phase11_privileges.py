"""Confirm function privileges on the lab runtime database. No data changes."""

from sqlalchemy import create_engine, text

URL = "postgresql+psycopg2://protrack_app:protrack_app_dev@127.0.0.1:54329/protrack_empty"
engine = create_engine(URL)
signatures = (
    "protrack_bind_tenant(uuid)",
    "protrack_bind_user(uuid)",
    "protrack_bind_job(uuid)",
    "protrack_clear_tenant_bind()",
    "protrack_next_queued_job_id()",
    "protrack_auth_lookup_email(text)",
)
with engine.connect() as connection:
    who = connection.execute(
        text(
            """
            SELECT current_database(), current_user, inet_server_port(),
                   r.rolsuper, r.rolbypassrls
            FROM pg_roles r WHERE r.rolname = current_user
            """
        )
    ).one()
    print("DB", who[0], "ROLE", who[1], "PORT", who[2], "SUPER", who[3], "BYPASS", who[4])
    revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    print("REVISION", revision)
    for signature in signatures:
        allowed = connection.execute(
            text("SELECT has_function_privilege(current_user, :signature, 'EXECUTE')"),
            {"signature": f"public.{signature}"},
        ).scalar()
        owner = connection.execute(
            text(
                """
                SELECT r.rolname
                FROM pg_proc p
                JOIN pg_namespace n ON n.oid = p.pronamespace
                JOIN pg_roles r ON r.oid = p.proowner
                WHERE n.nspname = 'public' AND p.proname = :name
                """
            ),
            {"name": signature.split("(")[0]},
        ).scalar()
        print(f"GRANT {signature} execute={allowed} owner={owner}")
    rejected = False
    try:
        with connection.begin_nested():
            connection.execute(text("SELECT public.protrack_bind_user(CAST(:id AS uuid))"), {"id": "00000000-0000-4000-8000-000000000099"})
    except Exception as exc:
        rejected = "42501" in str(exc) or "tenant context rejected" in str(exc).lower()
    print("UNKNOWN_USER_REJECTED", rejected)
    connection.rollback()
engine.dispose()
