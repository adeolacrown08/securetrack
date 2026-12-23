from datetime import datetime
from uuid import UUID

import pytest

ASSETS_URL = "/api/v1/assets"


def test_create_asset(client, valid_asset):
    response = client.post(ASSETS_URL, json=valid_asset)

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == valid_asset["name"]
    assert data["criticality"] == "critical"
    assert data["internet_exposed"] is True

    assert UUID(data["id"]).version == 4
    assert datetime.fromisoformat(data["created_at"]).tzinfo is not None


def test_list_empty_assets(client):
    response = client.get(ASSETS_URL)

    assert response.status_code == 200
    assert response.json() == []


def test_list_assets(client, valid_asset):
    created = client.post(ASSETS_URL, json=valid_asset)

    assert created.status_code == 201

    response = client.get(ASSETS_URL)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0] == created.json()


def test_get_asset_by_id(client, valid_asset):
    created = client.post(ASSETS_URL, json=valid_asset)

    assert created.status_code == 201

    asset_id = created.json()["id"]

    response = client.get(f"{ASSETS_URL}/{asset_id}")

    assert response.status_code == 200
    assert response.json() == created.json()


def test_asset_not_found(client):
    asset_id = "00000000-0000-4000-8000-000000000000"

    response = client.get(f"{ASSETS_URL}/{asset_id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Asset not found"


def test_invalid_asset_id(client):
    response = client.get(f"{ASSETS_URL}/invalid-uuid")

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field,value,error_type",
    [
        ("criticality", "extreme", "enum"),
        ("ip_address", "999.999.999.999", "ip_any_address"),
        ("name", "", "string_too_short"),
        ("name", "A" * 101, "string_too_long"),
        ("environment", "unknown", "enum"),
        ("asset_type", "unknown", "enum"),
        ("is_admin", True, "extra_forbidden"),
        ("id", "123", "extra_forbidden"),
        ("created_at", "2020-01-01", "extra_forbidden"),
    ],
)
def test_reject_invalid_asset(client, valid_asset, field, value, error_type):
    existing = client.post(ASSETS_URL, json=valid_asset)
    assert existing.status_code == 201

    before = client.get(ASSETS_URL).json()

    valid_asset[field] = value

    response = client.post(ASSETS_URL, json=valid_asset)

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert any(
        error["loc"] == ["body", field] and error["type"] == error_type
        for error in errors
    )

    after = client.get(ASSETS_URL).json()

    assert after == before


def test_missing_required_field(client, valid_asset):
    del valid_asset["owner"]

    response = client.post(ASSETS_URL, json=valid_asset)

    assert response.status_code == 422

    assert any(
        error["loc"] == ["body", "owner"] and error["type"] == "missing"
        for error in response.json()["detail"]
    )

    assert client.get(ASSETS_URL).json() == []
