"""Run an explicit, guarded Alembic migration against a named database."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alembic import command
from alembic.config import Config

from app.database_safety import artifact_snapshot, assert_artifacts_unchanged, assert_migration_target


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database-url", required=True, help="Explicit SQLAlchemy database URL")
    parser.add_argument("--disposable", action="store_true", help="Require an isolated /private/tmp SQLite target")
    args = parser.parse_args()
    assert_migration_target(args.database_url, require_disposable=args.disposable)
    snapshot = artifact_snapshot()
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", args.database_url)
    try:
        command.upgrade(config, "head")
    finally:
        assert_artifacts_unchanged(snapshot)


if __name__ == "__main__":
    main()
