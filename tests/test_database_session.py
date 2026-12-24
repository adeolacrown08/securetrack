from uuid import uuid4

import pytest
from sqlalchemy import text

from app.db import session as database_session


@pytest.fixture
def isolated_database_engine(monkeypatch, test_settings):
    database_session.get_session_factory.cache_clear()
    database_session.get_engine.cache_clear()

    monkeypatch.setattr(
        database_session,
        "get_settings",
        lambda: test_settings,
    )

    engine = database_session.get_engine()

    try:
        with engine.connect() as connection:
            identity = connection.execute(
                text("SELECT current_user, current_database(), current_schema()")
            ).one()

            assert tuple(identity) == (
                "securetrack_app",
                "securetrack_test",
                "securetrack",
            )

        yield engine

    finally:
        engine.dispose()
        database_session.get_session_factory.cache_clear()
        database_session.get_engine.cache_clear()


def test_database_engine_configuration(
    isolated_database_engine,
):
    engine = isolated_database_engine

    assert engine.url.database == "securetrack_test"
    assert engine.url.username == "securetrack_app"
    assert engine.url.port == 5433

    assert engine.pool.size() == 5
    assert engine.pool.timeout() == 30
    assert engine.echo is False
    assert engine.hide_parameters is True

    assert database_session.get_engine() is engine


def test_session_factory_configuration(
    isolated_database_engine,
):
    factory = database_session.get_session_factory()

    assert database_session.get_session_factory() is factory

    with factory() as session:
        assert session.bind is isolated_database_engine
        assert session.autoflush is False
        assert session.expire_on_commit is False


def test_database_session_identity(
    isolated_database_engine,
):
    dependency = database_session.get_db()

    try:
        session = next(dependency)

        identity = session.execute(
            text(
                "SELECT current_user, "
                "current_database(), "
                "current_setting('application_name')"
            )
        ).one()

        assert tuple(identity) == (
            "securetrack_app",
            "securetrack_test",
            "securetrack-api",
        )

    finally:
        dependency.close()

    assert isolated_database_engine.pool.checkedout() == 0


def test_database_session_normal_completion(
    isolated_database_engine,
):
    dependency = database_session.get_db()

    try:
        session = next(dependency)

        assert session.execute(text("SELECT 1")).scalar_one() == 1

        with pytest.raises(StopIteration):
            next(dependency)

    finally:
        dependency.close()

    assert isolated_database_engine.pool.checkedout() == 0


def test_database_session_rollback_on_exception(
    isolated_database_engine,
):
    asset_id = uuid4()
    dependency = database_session.get_db()

    try:
        session = next(dependency)

        session.execute(
            text(
                "INSERT INTO securetrack.assets "
                "(id, name, asset_type, environment, "
                "criticality, internet_exposed, "
                "owner, created_at) "
                "VALUES "
                "(:id, :name, :asset_type, :environment, "
                ":criticality, false, :owner, NOW())"
            ),
            {
                "id": asset_id,
                "name": "rollback-test-asset",
                "asset_type": "server",
                "environment": "testing",
                "criticality": "low",
                "owner": "Security Engineering",
            },
        )

        count = session.execute(
            text("SELECT COUNT(*) FROM securetrack.assets WHERE id = :id"),
            {"id": asset_id},
        ).scalar_one()

        assert count == 1

        with pytest.raises(
            RuntimeError,
            match="Simulated transaction failure",
        ):
            dependency.throw(RuntimeError("Simulated transaction failure"))

    finally:
        dependency.close()

    with isolated_database_engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM securetrack.assets WHERE id = :id"),
            {"id": asset_id},
        ).scalar_one()

        assert count == 0

    assert isolated_database_engine.pool.checkedout() == 0
