from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

INSERT_ASSET = text(
    """
    INSERT INTO securetrack.assets (
        id,
        name,
        asset_type,
        environment,
        criticality,
        ip_address,
        internet_exposed,
        owner,
        created_at
    )
    VALUES (
        :id,
        :name,
        :asset_type,
        :environment,
        :criticality,
        CAST(:ip_address AS inet),
        :internet_exposed,
        :owner,
        NOW()
    )
    """
)


@pytest.fixture
def database_asset():
    return {
        "id": uuid4(),
        "name": "database-integrity-test",
        "asset_type": "server",
        "environment": "testing",
        "criticality": "high",
        "ip_address": "10.0.1.25",
        "internet_exposed": False,
        "owner": "Security Engineering",
    }


@pytest.mark.parametrize(
    ("field", "invalid_value", "expected_sqlstate"),
    [
        ("name", "ab", "23514"),
        ("name", "   ", "23514"),
        ("owner", "a", "23514"),
        ("asset_type", "unknown", "23514"),
        ("environment", "unknown", "23514"),
        ("criticality", "extreme", "23514"),
        ("ip_address", "10.0.0.0/24", "23514"),
        ("ip_address", "2001:db8::/64", "23514"),
        ("ip_address", "999.999.999.999", "22P02"),
        ("name", None, "23502"),
        ("owner", None, "23502"),
        ("asset_type", None, "23502"),
        ("environment", None, "23502"),
        ("criticality", None, "23502"),
        ("internet_exposed", None, "23502"),
        ("name", "x" * 101, "22001"),
        ("owner", "x" * 101, "22001"),
    ],
    ids=[
        "short-name",
        "blank-name",
        "short-owner",
        "invalid-asset-type",
        "invalid-environment",
        "invalid-criticality",
        "ipv4-network-range",
        "ipv6-network-range",
        "malformed-ip-address",
        "null-name",
        "null-owner",
        "null-asset-type",
        "null-environment",
        "null-criticality",
        "null-internet-exposed",
        "oversized-name",
        "oversized-owner",
    ],
)
def test_database_rejects_invalid_asset(
    test_engine,
    database_asset,
    field,
    invalid_value,
    expected_sqlstate,
):
    database_asset[field] = invalid_value

    with test_engine.connect() as connection:
        transaction = connection.begin()

        try:
            with pytest.raises(DBAPIError) as error:
                connection.execute(
                    INSERT_ASSET,
                    database_asset,
                )

            assert error.value.orig.sqlstate == expected_sqlstate

        finally:
            transaction.rollback()


def test_duplicate_primary_key(
    test_engine,
    database_asset,
):
    with test_engine.connect() as connection:
        transaction = connection.begin()

        try:
            connection.execute(
                INSERT_ASSET,
                database_asset,
            )

            with pytest.raises(DBAPIError) as error:
                connection.execute(
                    INSERT_ASSET,
                    database_asset,
                )

            assert error.value.orig.sqlstate == "23505"

        finally:
            transaction.rollback()


@pytest.mark.parametrize(
    "ip_address",
    [
        "10.0.1.25",
        "2001:db8::1",
        None,
    ],
    ids=[
        "valid-ipv4",
        "valid-ipv6",
        "optional-ip-address",
    ],
)
def test_database_accepts_valid_asset(
    test_engine,
    database_asset,
    ip_address,
):
    database_asset["ip_address"] = ip_address

    with test_engine.connect() as connection:
        transaction = connection.begin()

        try:
            connection.execute(
                INSERT_ASSET,
                database_asset,
            )

            count = connection.execute(
                text("SELECT COUNT(*) FROM securetrack.assets WHERE id = :id"),
                {"id": database_asset["id"]},
            ).scalar_one()

            assert count == 1

        finally:
            transaction.rollback()


def test_database_crud_operations(
    test_engine,
    database_asset,
):
    asset_id = database_asset["id"]

    with test_engine.connect() as connection:
        transaction = connection.begin()

        try:
            # CREATE
            connection.execute(
                INSERT_ASSET,
                database_asset,
            )

            # READ
            name = connection.execute(
                text("SELECT name FROM securetrack.assets WHERE id = :id"),
                {"id": asset_id},
            ).scalar_one()

            assert name == database_asset["name"]

            # UPDATE
            result = connection.execute(
                text(
                    "UPDATE securetrack.assets "
                    "SET criticality = 'critical' "
                    "WHERE id = :id"
                ),
                {"id": asset_id},
            )

            assert result.rowcount == 1

            criticality = connection.execute(
                text("SELECT criticality FROM securetrack.assets WHERE id = :id"),
                {"id": asset_id},
            ).scalar_one()

            assert criticality == "critical"

            # DELETE
            result = connection.execute(
                text("DELETE FROM securetrack.assets WHERE id = :id"),
                {"id": asset_id},
            )

            assert result.rowcount == 1

            count = connection.execute(
                text("SELECT COUNT(*) FROM securetrack.assets WHERE id = :id"),
                {"id": asset_id},
            ).scalar_one()

            assert count == 0

        finally:
            transaction.rollback()
