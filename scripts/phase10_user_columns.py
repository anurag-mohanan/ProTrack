"""Column requirements for seeding a membership user. Prints names only."""

from sqlalchemy import create_engine, text

URL = "postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/protrack_phase4"
engine = create_engine(URL)
with engine.connect() as connection:
    rows = connection.execute(
        text(
            """
            SELECT column_name, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'users'
            ORDER BY ordinal_position
            """
        )
    )
    for name, nullable, default in rows:
        if nullable == "NO" and default is None:
            print("REQUIRED", name)
    role = connection.execute(
        text(
            """
            SELECT column_name, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'roles'
              AND is_nullable = 'NO' AND column_default IS NULL
            ORDER BY ordinal_position
            """
        )
    )
    print("ROLE_REQUIRED", ",".join(row[0] for row in role))
engine.dispose()
