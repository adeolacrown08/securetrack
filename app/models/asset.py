from datetime import UTC, datetime
from ipaddress import IPv4Address, IPv6Address
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    String,
    false,
)
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Asset(Base):
    __tablename__ = "assets"

    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(name)) >= 3",
            name="name_length",
        ),
        CheckConstraint(
            "char_length(btrim(owner)) >= 2",
            name="owner_length",
        ),
        CheckConstraint(
            "asset_type IN "
            "('server', 'database', 'application', 'endpoint', 'network')",
            name="asset_type_valid",
        ),
        CheckConstraint(
            "environment IN ('production', 'staging', 'development', 'testing')",
            name="environment_valid",
        ),
        CheckConstraint(
            "criticality IN ('critical', 'high', 'medium', 'low')",
            name="criticality_valid",
        ),
        CheckConstraint(
            "ip_address IS NULL OR "
            "masklen(ip_address) = "
            "CASE family(ip_address) WHEN 4 THEN 32 ELSE 128 END",
            name="ip_address_host_only",
        ),
        Index("ix_assets_environment", "environment"),
        Index("ix_assets_criticality", "criticality"),
        Index("ix_assets_created_at", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    asset_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    environment: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    criticality: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    ip_address: Mapped[IPv4Address | IPv6Address | None] = mapped_column(
        INET,
        nullable=True,
    )

    internet_exposed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )

    owner: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
