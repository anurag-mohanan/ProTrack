"""Apply revision 004 to existing lab databases. Does not create or drop databases."""

from __future__ import annotations

import os
import subprocess
import sys

DATABASES = (
    "protrack_empty",
    "protrack_auth_synth",
    "protrack_phase4",
    "protrack_rehearsal",
)
URL = "postgresql+psycopg2://protrack_migrator:protrack_migrator_dev@127.0.0.1:54329/{name}"


def main() -> None:
    for name in DATABASES:
        env = os.environ.copy()
        env["DATABASE_URL"] = URL.format(name=name)
        env.pop("PROTRACK_APP_DATABASE_URL", None)
        completed = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=os.getcwd(),
            env=env,
            text=True,
        )
        if completed.returncode != 0:
            raise SystemExit(f"{name} upgrade failed")
        print("UPGRADED", name)


if __name__ == "__main__":
    main()
