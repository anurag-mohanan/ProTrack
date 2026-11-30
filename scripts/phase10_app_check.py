"""App-role checks on protrack_phase10. Prints counts only."""

from sqlalchemy import create_engine, text

APP = "postgresql+psycopg2://protrack_app:protrack_app_dev@127.0.0.1:54329/protrack_phase10"
MIG = "postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/protrack_phase10"

migrator = create_engine(MIG)
with migrator.connect() as connection:
    who = connection.execute(text("SELECT current_database(), inet_server_port()")).one()
    if who[0] != "protrack_phase10" or int(who[1]) != 54329:
        raise SystemExit(who)
    user_id = connection.execute(text("SELECT id FROM users WHERE is_active IS TRUE LIMIT 1")).scalar()
migrator.dispose()

engine = create_engine(APP)
with engine.connect() as connection:
    role = connection.execute(
        text(
            "SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
        )
    ).one()
    print("ROLE", role[0], "super", role[1], "bypass", role[2])
    privilege = connection.execute(
        text(
            "SELECT has_function_privilege('protrack_app', 'public.protrack_bind_tenant(uuid)', 'EXECUTE')"
        )
    ).scalar()
    print("BIND_TENANT_EXECUTE", privilege)
    unbound = connection.execute(text("SELECT COUNT(*) FROM projects")).scalar()
    print("PROJECTS_UNBOUND", unbound)
    connection.execute(
        text("SELECT public.protrack_bind_user(CAST(:user_id AS uuid))"),
        {"user_id": user_id},
    )
    print("PROJECTS_BOUND", connection.execute(text("SELECT COUNT(*) FROM projects")).scalar())
    print("CUSTOMERS_BOUND", connection.execute(text("SELECT COUNT(*) FROM customers")).scalar())
    print("QUOTES_BOUND", connection.execute(text("SELECT COUNT(*) FROM quotes")).scalar())
    print("TICKETS_BOUND", connection.execute(text("SELECT COUNT(*) FROM tickets")).scalar())
    print("EXPENSES_BOUND", connection.execute(text("SELECT COUNT(*) FROM expenses")).scalar())
    print("DOCUMENTS_BOUND", connection.execute(text("SELECT COUNT(*) FROM document_assets")).scalar())
    denied = False
    try:
        with connection.begin_nested():
            connection.execute(text("SELECT public.protrack_bind_tenant(CAST(:id AS uuid))"), {"id": user_id})
    except Exception as exc:
        denied = "permission denied" in str(exc).lower()
    print("DIRECT_BIND_DENIED", denied)
    connection.rollback()
engine.dispose()
