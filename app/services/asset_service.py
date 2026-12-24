from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.schemas.asset import AssetCreate, AssetResponse


def create_asset(
    db: Session,
    asset: AssetCreate,
) -> AssetResponse:
    database_asset = Asset(**asset.model_dump())

    try:
        db.add(database_asset)
        db.flush()
        db.refresh(database_asset)

        response = AssetResponse.model_validate(database_asset)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def list_assets(db: Session) -> list[AssetResponse]:
    statement = select(Asset).order_by(
        Asset.created_at,
        Asset.id,
    )

    assets = db.scalars(statement).all()

    return [AssetResponse.model_validate(asset) for asset in assets]


def get_asset(
    db: Session,
    asset_id: UUID,
) -> AssetResponse | None:
    asset = db.get(Asset, asset_id)

    if asset is None:
        return None

    return AssetResponse.model_validate(asset)
