from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool, text

from app.core.config import get_migration_settings
from app.db.base import Base
from app.models import Asset

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

assert Asset.__table__.metadata is target_metadata

SCHEMA_NAME = "securetrack"


def include_name(name, type_, parent_names):
    if type_ == "schema":
        return name == SCHEMA_NAME

    return True


def run_migrations_offline() -> None:
    settings = get_migration_settings()

    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        include_name=include_name,
        version_table_schema=SCHEMA_NAME,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    settings = get_migration_settings()

    connectable = create_engine(
        settings.database_url,
        poolclass=pool.NullPool,
        echo=False,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 5,
            "application_name": "securetrack-migrations",
            "options": "-csearch_path=pg_catalog",
        },
    )

    try:
        with connectable.connect() as connection:
            identity = connection.execute(
                text("SELECT current_user, current_database()")
            ).one()

            if identity[0] != settings.postgres_migration_user:
                raise RuntimeError("Unexpected migration identity")

            if identity[1] != settings.postgres_db:
                raise RuntimeError("Unexpected migration database")

            connection.rollback()

            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                include_schemas=True,
                include_name=include_name,
                version_table_schema=SCHEMA_NAME,
                compare_type=True,
                compare_server_default=True,
            )

            with context.begin_transaction():
                context.run_migrations()

    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
