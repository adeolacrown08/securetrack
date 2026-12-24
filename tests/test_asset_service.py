from unittest.mock import Mock

import pytest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.schemas.asset import AssetCreate
from app.services.asset_service import create_asset


@pytest.mark.parametrize(
    "failure_point",
    ["flush", "refresh", "commit"],
)
def test_create_asset_rollback(
    test_engine,
    valid_asset,
    monkeypatch,
    failure_point,
):
    asset = AssetCreate(**valid_asset)

    with Session(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    ) as session:
        original_rollback = session.rollback

        rollback_spy = Mock(
            wraps=original_rollback,
        )

        monkeypatch.setattr(
            session,
            "rollback",
            rollback_spy,
        )

        def simulate_failure(*args, **kwargs):
            if failure_point in ("refresh", "commit"):
                count = session.execute(
                    text("SELECT COUNT(*) FROM securetrack.assets WHERE name = :name"),
                    {"name": asset.name},
                ).scalar_one()

                assert count == 1

            raise SQLAlchemyError(f"Simulated {failure_point} failure")

        monkeypatch.setattr(
            session,
            failure_point,
            simulate_failure,
        )

        with pytest.raises(
            SQLAlchemyError,
            match=f"Simulated {failure_point} failure",
        ):
            create_asset(session, asset)

        rollback_spy.assert_called_once()

        assert not session.in_transaction()

    with test_engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM securetrack.assets WHERE name = :name"),
            {"name": asset.name},
        ).scalar_one()

        assert count == 0
