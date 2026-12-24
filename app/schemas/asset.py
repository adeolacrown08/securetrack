from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress


class AssetType(StrEnum):
    SERVER = "server"
    DATABASE = "database"
    APPLICATION = "application"
    ENDPOINT = "endpoint"
    NETWORK = "network"


class Environment(StrEnum):
    PRODUCTION = "production"
    STAGING = "staging"
    DEVELOPMENT = "development"
    TESTING = "testing"


class Criticality(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AssetCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str = Field(min_length=3, max_length=100)
    asset_type: AssetType
    environment: Environment
    criticality: Criticality
    ip_address: IPvAnyAddress | None = None
    internet_exposed: bool = False
    owner: str = Field(min_length=2, max_length=100)


class AssetResponse(AssetCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
