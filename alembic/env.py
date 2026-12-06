from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.database_safety import artifact_snapshot, assert_artifacts_unchanged, assert_migration_target
from app.database import Base

config = context.config
x_arguments = context.get_x_argument(as_dictionary=True)
database_url = x_arguments.get("database_url") or config.get_main_option("sqlalchemy.url")
require_disposable = x_arguments.get("disposable") == "1"
assert_migration_target(database_url, require_disposable=require_disposable)
config.set_main_option("sqlalchemy.url", database_url)
preserved_artifact_snapshot = artifact_snapshot()
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()
    assert_artifacts_unchanged(preserved_artifact_snapshot)


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool
    )
    with connectable.connect() as connection:
        # SQLite batch alteration replaces referenced tables. Its foreign-key
        # PRAGMA must stay disabled for the migration connection; application
        # engines enable it for every normal runtime connection.
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()
    assert_artifacts_unchanged(preserved_artifact_snapshot)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
