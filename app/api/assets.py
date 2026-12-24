from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.asset import AssetCreate, AssetResponse
from app.services import asset_service

router = APIRouter(
    prefix="/api/v1/assets",
    tags=["Assets"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_asset(
    asset: AssetCreate,
    db: DatabaseSession,
) -> AssetResponse:
    return asset_service.create_asset(db, asset)


@router.get(
    "",
    response_model=list[AssetResponse],
)
def list_assets(
    db: DatabaseSession,
) -> list[AssetResponse]:
    return asset_service.list_assets(db)


@router.get(
    "/{asset_id}",
    response_model=AssetResponse,
)
def get_asset(
    asset_id: UUID,
    db: DatabaseSession,
) -> AssetResponse:
    asset = asset_service.get_asset(db, asset_id)

    if asset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found",
        )

    return asset
