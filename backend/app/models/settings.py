"""Platform settings models."""
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Boolean,
    Integer,
    ForeignKey,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB

from app.core.database import Base


class PlatformSettings(Base):
    """Global platform settings (single row)."""
    __tablename__ = "platform_settings"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    site_name: Mapped[str] = mapped_column(String(100), default="ShopFlow", nullable=False)
    site_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    favicon_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    default_currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    supported_currencies: Mapped[list] = mapped_column(
        JSONB,
        default=lambda: ["INR"],
        nullable=False,
    )
    maintenance_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    maintenance_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    razorpay_key_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    razorpay_key_secret: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    razorpay_webhook_secret: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    smtp_config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    social_links: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    seo_global: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    def __repr__(self) -> str:
        return f"<PlatformSettings(id={self.id})>"


class ReservedSlug(Base):
    """Reserved subdomain slugs."""
    __tablename__ = "reserved_slugs"
    
    slug: Mapped[str] = mapped_column(String(100), primary_key=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    
    def __repr__(self) -> str:
        return f"<ReservedSlug(slug={self.slug})>"