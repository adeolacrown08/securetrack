from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.schemas.asset import AssetCreate, AssetResponse

_assets: dict[UUID, AssetResponse] = {}


def create_asset(asset: AssetCreate) -> AssetResponse:
    new_asset = AssetResponse(
        id=uuid4(),
        created_at=datetime.now(UTC),
        **asset.model_dump(),
    )

    _assets[new_asset.id] = new_asset

    return new_asset


def list_assets() -> list[AssetResponse]:
    return list(_assets.values())


def get_asset(asset_id: UUID) -> AssetResponse | None:
    return _assets.get(asset_id)
