from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.schemas.asset import AssetCreate, AssetResponse
from app.services import asset_service

router = APIRouter(
    prefix="/api/v1/assets",
    tags=["Assets"],
)


@router.post(
    "",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_asset(asset: AssetCreate) -> AssetResponse:
    return asset_service.create_asset(asset)


@router.get(
    "",
    response_model=list[AssetResponse],
)
def list_assets() -> list[AssetResponse]:
    return asset_service.list_assets()


@router.get(
    "/{asset_id}",
    response_model=AssetResponse,
)
def get_asset(asset_id: UUID) -> AssetResponse:
    asset = asset_service.get_asset(asset_id)

    if asset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found",
        )

    return asset
