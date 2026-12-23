import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import asset_service


@pytest.fixture(autouse=True)
def reset_asset_store():
    asset_service._assets.clear()
    yield
    asset_service._assets.clear()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def valid_asset():
    return {
        "name": "production-payment-api",
        "asset_type": "server",
        "environment": "production",
        "criticality": "critical",
        "ip_address": "10.0.1.25",
        "internet_exposed": True,
        "owner": "Payments Engineering",
    }
