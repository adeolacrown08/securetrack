import pytest
from pydantic import ValidationError

from app.core.config import (
    MigrationSettings,
    Settings,
    get_migration_settings,
    get_settings,
)


@pytest.fixture
def isolated_configuration(monkeypatch, test_settings):
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("APP_DEBUG", "false")
    monkeypatch.setenv("POSTGRES_HOST", "127.0.0.1")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("POSTGRES_DB", "securetrack_test")

    monkeypatch.setenv(
        "POSTGRES_APP_USER",
        test_settings.postgres_app_user,
    )

    monkeypatch.setenv(
        "POSTGRES_APP_PASSWORD",
        test_settings.postgres_app_password.get_secret_value(),
    )

    monkeypatch.setenv(
        "POSTGRES_MIGRATION_USER",
        "securetrack_migrator",
    )

    monkeypatch.setenv(
        "POSTGRES_MIGRATION_PASSWORD",
        "synthetic-migration-password",
    )

    get_settings.cache_clear()
    get_migration_settings.cache_clear()

    yield

    get_settings.cache_clear()
    get_migration_settings.cache_clear()


def test_application_settings(isolated_configuration):
    settings = get_settings()

    assert settings.app_env == "testing"
    assert settings.app_debug is False
    assert settings.postgres_db == "securetrack_test"
    assert settings.postgres_port == 5433
    assert settings.postgres_app_user == "securetrack_app"

    assert get_settings() is settings


def test_application_database_url(isolated_configuration):
    settings = get_settings()
    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.username == "securetrack_app"
    assert url.database == "securetrack_test"
    assert url.host == "127.0.0.1"
    assert url.port == 5433

    assert url.password == settings.postgres_app_password.get_secret_value()


def test_migration_settings(isolated_configuration):
    settings = get_migration_settings()

    assert isinstance(settings, MigrationSettings)
    assert settings.postgres_db == "securetrack_test"
    assert settings.postgres_port == 5433
    assert settings.postgres_migration_user == "securetrack_migrator"

    assert get_migration_settings() is settings


def test_database_identity_separation(isolated_configuration):
    application = get_settings()
    migration = get_migration_settings()

    assert application.database_url.username != migration.database_url.username

    assert application.database_url.password != migration.database_url.password

    assert "postgres_migration_password" not in Settings.model_fields
    assert "postgres_app_password" not in MigrationSettings.model_fields

    assert "postgres_password" not in Settings.model_fields
    assert "postgres_password" not in MigrationSettings.model_fields


def test_password_redaction(isolated_configuration):
    application = get_settings()
    migration = get_migration_settings()

    for settings in (application, migration):
        url = settings.database_url

        assert url.password not in str(url)
        assert url.password not in repr(settings)
        assert "***" in str(url)


@pytest.mark.parametrize("invalid_port", ["0", "65536", "-1"])
def test_invalid_database_port(
    isolated_configuration,
    monkeypatch,
    invalid_port,
):
    monkeypatch.setenv("POSTGRES_PORT", invalid_port)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_application_environment(
    isolated_configuration,
    monkeypatch,
):
    monkeypatch.setenv("APP_ENV", "unknown")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_missing_application_password(
    isolated_configuration,
    monkeypatch,
):
    monkeypatch.delenv("POSTGRES_APP_PASSWORD")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
