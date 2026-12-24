import logging

import pytest
from sqlalchemy.exc import (
    IntegrityError,
    OperationalError,
    SQLAlchemyError,
)
from sqlalchemy.exc import TimeoutError as DatabaseTimeoutError

from app.services import asset_service


class SimulatedDatabaseError(Exception):
    def __init__(self, sqlstate: str) -> None:
        self.sqlstate = sqlstate
        super().__init__("SENSITIVE_DATABASE_ERROR")


@pytest.mark.parametrize(
    ("error", "expected_status", "expected_detail", "expected_event"),
    [
        (
            OperationalError(
                "SELECT sensitive_data",
                {"password": "SENSITIVE_PASSWORD"},
                Exception("SENSITIVE_DATABASE_ERROR"),
            ),
            503,
            "Service temporarily unavailable",
            "database_unavailable",
        ),
        (
            DatabaseTimeoutError("SENSITIVE_POOL_DETAILS"),
            503,
            "Service temporarily unavailable",
            "database_unavailable",
        ),
        (
            IntegrityError(
                "INSERT INTO securetrack.assets",
                {"password": "SENSITIVE_PASSWORD"},
                SimulatedDatabaseError("23505"),
            ),
            409,
            "Resource conflict",
            "database_integrity_error",
        ),
        (
            IntegrityError(
                "INSERT INTO securetrack.assets",
                {"password": "SENSITIVE_PASSWORD"},
                SimulatedDatabaseError("23514"),
            ),
            500,
            "Internal server error",
            "database_integrity_error",
        ),
        (
            SQLAlchemyError("SENSITIVE_DATABASE_ERROR"),
            500,
            "Internal server error",
            "unexpected_database_error",
        ),
    ],
    ids=[
        "database-unavailable",
        "connection-pool-timeout",
        "unique-constraint-violation",
        "check-constraint-violation",
        "unexpected-database-error",
    ],
)
def test_database_exception_response(
    client,
    monkeypatch,
    caplog,
    error,
    expected_status,
    expected_detail,
    expected_event,
):
    def raise_database_error(*args, **kwargs):
        raise error

    monkeypatch.setattr(
        asset_service,
        "list_assets",
        raise_database_error,
    )

    with caplog.at_level(
        logging.ERROR,
        logger="securetrack.database",
    ):
        response = client.get("/api/v1/assets")

    assert response.status_code == expected_status

    assert response.json() == {
        "detail": expected_detail,
    }

    assert f"event={expected_event}" in caplog.text

    assert f"exception={type(error).__name__}" in caplog.text

    sensitive_values = (
        "SENSITIVE_PASSWORD",
        "SENSITIVE_DATABASE_ERROR",
        "SENSITIVE_POOL_DETAILS",
        "SELECT sensitive_data",
        "INSERT INTO securetrack.assets",
    )

    for value in sensitive_values:
        assert value not in response.text
        assert value not in caplog.text
