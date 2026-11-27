from sqlalchemy import create_engine, text

engine = create_engine(
    "postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/protrack_phase9"
)
with engine.connect() as connection:
    who = connection.execute(
        text("SELECT current_database(), current_user, inet_server_port()")
    ).one()
    tables = connection.execute(
        text(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema='public' AND table_type='BASE TABLE'"
        )
    ).scalar()
    try:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    except Exception:
        revision = "NONE"
        connection.rollback()
print(f"db={who[0]} role={who[1]} port={who[2]} tables={tables} revision={revision}")
engine.dispose()
