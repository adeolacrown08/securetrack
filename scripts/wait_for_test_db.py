import os
import time
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from app.core.config import MigrationSettings, Settings

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_ENV_FILE = PROJECT_ROOT / ".env.test"

MAX_ATTEMPTS = 15
RETRY_INTERVAL = 2


def verify_connection(settings, expected_user: str) -> None:
    engine = create_engine(
        settings.database_url,
        poolclass=NullPool,
        echo=False,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 3,
            "application_name": "securetrack-readiness",
        },
    )

    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                with engine.connect() as connection:
                    identity = connection.execute(
                        text(
                            "SELECT current_user, current_database(), current_schema()"
                        )
                    ).one()

                    if tuple(identity) != (
                        expected_user,
                        "securetrack_test",
                        "securetrack",
                    ):
                        raise SystemExit(
                            "Unexpected database identity. "
                            "Readiness verification aborted."
                        )

                print(f"{expected_user}: authenticated readiness PASS")
                return

            except OperationalError:
                print(
                    f"{expected_user}: "
                    f"connection attempt {attempt}/{MAX_ATTEMPTS} failed"
                )

                if attempt < MAX_ATTEMPTS:
                    time.sleep(RETRY_INTERVAL)

        raise SystemExit(f"{expected_user}: database readiness timeout.")

    finally:
        engine.dispose()


def main() -> None:
    if not TEST_ENV_FILE.is_file():
        raise SystemExit("Test environment file not found.")

    conflicts = [key for key in os.environ if key.startswith(("POSTGRES_", "APP_"))]

    if conflicts:
        raise SystemExit("Conflicting environment variables detected.")

    application = Settings(_env_file=TEST_ENV_FILE)
    migration = MigrationSettings(_env_file=TEST_ENV_FILE)

    for settings in (application, migration):
        if (
            settings.postgres_host != "127.0.0.1"
            or settings.postgres_port != 5433
            or settings.postgres_db != "securetrack_test"
        ):
            raise SystemExit(
                "Unsafe database configuration. Readiness verification aborted."
            )

    if (
        application.app_env != "testing"
        or application.app_debug
        or application.postgres_app_user != "securetrack_app"
        or migration.postgres_migration_user != "securetrack_migrator"
    ):
        raise SystemExit("Unexpected application or migration configuration.")

    verify_connection(
        migration,
        "securetrack_migrator",
    )

    verify_connection(
        application,
        "securetrack_app",
    )

    print("\nAuthenticated database readiness: PASS")


if __name__ == "__main__":
    main()
