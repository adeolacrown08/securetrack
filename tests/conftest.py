import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.db.session import get_db
from app.main import app

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_ENV_FILE = PROJECT_ROOT / ".env.test"


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    if not TEST_ENV_FILE.is_file():
        pytest.exit("Test configuration file not found.")

    conflicts = [key for key in os.environ if key.startswith(("POSTGRES_", "APP_"))]

    if conflicts:
        pytest.exit("Conflicting environment variables detected.")

    settings = Settings(_env_file=TEST_ENV_FILE)

    if (
        settings.app_env != "testing"
        or settings.app_debug
        or settings.postgres_db != "securetrack_test"
        or settings.postgres_host != "127.0.0.1"
        or settings.postgres_port != 5433
        or settings.postgres_app_user != "securetrack_app"
    ):
        pytest.exit("Unsafe test database configuration.")

    return settings


@pytest.fixture(scope="session")
def test_engine(
    test_settings: Settings,
) -> Generator[Engine, None, None]:
    engine = create_engine(
        test_settings.database_url,
        poolclass=NullPool,
        echo=False,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 5,
            "application_name": "securetrack-tests",
        },
    )

    try:
        with engine.connect() as connection:
            identity = connection.execute(
                text("SELECT current_user, current_database(), current_schema()")
            ).one()

            if tuple(identity) != (
                "securetrack_app",
                "securetrack_test",
                "securetrack",
            ):
                pytest.exit("Unexpected test database identity.")

            asset_count = connection.execute(
                text("SELECT COUNT(*) FROM securetrack.assets")
            ).scalar_one()

            if asset_count != 0:
                pytest.exit("Test database is not empty.")

        yield engine

    finally:
        engine.dispose()


@pytest.fixture
def db_session(
    test_engine: Engine,
) -> Generator[Session, None, None]:
    with test_engine.connect() as connection:
        transaction = connection.begin()

        session = Session(
            bind=connection,
            autoflush=False,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session

        finally:
            session.close()

            if not transaction.is_active:
                pytest.fail("Test transaction isolation was compromised.")

            transaction.rollback()


@pytest.fixture
def client(
    db_session: Session,
) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def valid_asset() -> dict:
    return {
        "name": "production-payment-api",
        "asset_type": "server",
        "environment": "production",
        "criticality": "critical",
        "ip_address": "10.0.1.25",
        "internet_exposed": True,
        "owner": "Payments Engineering",
    }
