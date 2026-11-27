"""Explicit command for a SQLite-to-PostgreSQL rehearsal. Not used at API startup."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlalchemy import create_engine

from app.migration.sqlite_to_pg.loader import migrate
from app.migration.sqlite_to_pg.reconcile import reconcile
from app.migration.sqlite_to_pg.source import connect_readonly, integrity_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load a SQLite copy into an isolated PostgreSQL database.")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--target-url", required=True)
    parser.add_argument("--port", type=int, default=54329)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)

    source = connect_readonly(args.source)
    try:
        integrity = integrity_report(source)
    finally:
        source.close()
    if integrity["integrity_check"] != "ok":
        raise SystemExit(f"Source integrity check failed: {integrity}")

    loaded = migrate(source=args.source, target_url=args.target_url, port=args.port)
    engine = create_engine(args.target_url)
    source = connect_readonly(args.source)
    try:
        with engine.connect() as connection:
            checked = reconcile(source, connection)
    finally:
        source.close()
        engine.dispose()
    report = {"integrity": integrity, "load": loaded, "reconcile": checked}
    text = json.dumps(report, default=str, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 0 if loaded["overall"] == "PASS" and checked["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
