import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from app.core.config import MigrationSettings

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_ENV_FILE = PROJECT_ROOT / ".env.test"


def main() -> None:
    if not TEST_ENV_FILE.is_file():
        raise SystemExit("Test configuration file not found.")

    conflicts = sorted(key for key in os.environ if key.startswith("POSTGRES_"))

    if conflicts:
        raise SystemExit("Conflicting database environment variables detected.")

    settings = MigrationSettings(
        _env_file=TEST_ENV_FILE,
    )

    if (
        settings.postgres_db != "securetrack_test"
        or settings.postgres_host != "127.0.0.1"
        or settings.postgres_port != 5433
        or settings.postgres_migration_user != "securetrack_migrator"
    ):
        raise SystemExit("Unsafe test database configuration. Migration aborted.")

    engine = create_engine(
        settings.database_url,
        poolclass=NullPool,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )

    try:
        with engine.connect() as connection:
            identity = connection.execute(
                text("SELECT current_user, current_database(), current_schema()")
            ).one()

            if tuple(identity) != (
                "securetrack_migrator",
                "securetrack_test",
                "securetrack",
            ):
                raise SystemExit("Unexpected database identity. Migration aborted.")

            print("Test database identity verified: PASS", flush=True)

    finally:
        engine.dispose()

    migration_env = os.environ.copy()

    migration_env.update(
        {
            "POSTGRES_HOST": settings.postgres_host,
            "POSTGRES_PORT": str(settings.postgres_port),
            "POSTGRES_DB": settings.postgres_db,
            "POSTGRES_MIGRATION_USER": (settings.postgres_migration_user),
            "POSTGRES_MIGRATION_PASSWORD": (
                settings.postgres_migration_password.get_secret_value()
            ),
            "APP_ENV": "testing",
            "APP_DEBUG": "false",
        }
    )

    for arguments in (
        ["upgrade", "head"],
        ["current", "--verbose"],
        ["check"],
    ):
        subprocess.run(
            [sys.executable, "-m", "alembic", *arguments],
            cwd=PROJECT_ROOT,
            env=migration_env,
            check=True,
        )

    print("\nTest database migration: PASS")


if __name__ == "__main__":
    main()
