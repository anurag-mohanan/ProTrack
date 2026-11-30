from sqlalchemy import create_engine, text

URL = "postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/protrack_empty"
engine = create_engine(URL)
with engine.connect() as connection:
    print(
        "STATUS",
        connection.execute(
            text("SELECT status::text, COUNT(*) FROM background_jobs GROUP BY 1")
        ).all(),
    )
    print(
        "DUE",
        connection.execute(
            text(
                """
                SELECT COUNT(*) FILTER (WHERE status::text = 'queued') AS queued,
                       COUNT(*) FILTER (
                           WHERE status::text = 'queued' AND run_after <= now()
                       ) AS due,
                       COUNT(*) FILTER (
                           WHERE status::text = 'queued' AND run_after <= CURRENT_TIMESTAMP
                       ) AS due_current
                FROM background_jobs
                """
            )
        ).one(),
    )
    print("TYPE", connection.execute(text(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name='background_jobs' AND column_name='status'"
    )).scalar())
engine.dispose()
