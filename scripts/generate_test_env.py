import os
import secrets
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_ENV_FILE = PROJECT_ROOT / ".env.test"


def main() -> None:
    if TEST_ENV_FILE.exists():
        raise SystemExit(
            "Test environment file already exists. "
            "Refusing to overwrite existing credentials."
        )

    credentials = {
        "POSTGRES_PASSWORD": secrets.token_hex(32),
        "POSTGRES_MIGRATION_PASSWORD": secrets.token_hex(32),
        "POSTGRES_APP_PASSWORD": secrets.token_hex(32),
    }

    configuration = {
        "POSTGRES_DB": "securetrack_test",
        "POSTGRES_HOST": "127.0.0.1",
        "POSTGRES_PORT": "5433",
        "POSTGRES_USER": "securetrack_admin",
        "POSTGRES_PASSWORD": credentials["POSTGRES_PASSWORD"],
        "POSTGRES_MIGRATION_USER": "securetrack_migrator",
        "POSTGRES_MIGRATION_PASSWORD": credentials["POSTGRES_MIGRATION_PASSWORD"],
        "POSTGRES_APP_USER": "securetrack_app",
        "POSTGRES_APP_PASSWORD": credentials["POSTGRES_APP_PASSWORD"],
        "APP_ENV": "testing",
        "APP_DEBUG": "false",
    }

    if os.environ.get("GITHUB_ACTIONS") == "true":
        for password in credentials.values():
            print(f"::add-mask::{password}", flush=True)

    previous_umask = os.umask(0o077)

    try:
        with TEST_ENV_FILE.open("x", encoding="utf-8") as file:
            for key, value in configuration.items():
                file.write(f"{key}={value}\n")
    finally:
        os.umask(previous_umask)

    TEST_ENV_FILE.chmod(0o600)

    print("Isolated test environment generated successfully.")
    print("Database: securetrack_test")
    print("Database port: 5433")
    print("Independent database credentials: configured")
    print("Credential file permissions: 600")


if __name__ == "__main__":
    main()
