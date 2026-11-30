from sqlalchemy import create_engine, text

URL = "postgresql+psycopg2://protrack_app:protrack_app_dev@127.0.0.1:54329/protrack_empty"
engine = create_engine(URL)
with engine.connect() as connection:
    print("USER", connection.execute(text("SELECT current_user")).scalar())
    try:
        print("NEXT", connection.execute(text("SELECT public.protrack_next_queued_job_id()")).scalar())
    except Exception as exc:
        print("ERR", type(exc).__name__, str(exc).splitlines()[0])
    connection.rollback()
engine.dispose()
