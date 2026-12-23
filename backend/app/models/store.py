"""Store model."""
import enum
from datetime import datetime
from typing import Optional, List
from uuid import UUID, uuid4

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Enum,
    Integer,
    Boolean,
    ForeignKey,
    Index,
    func,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.types import GUID as PG_UUID, JSONType as JSONB

from app.core.database import Base


class DomainStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    FAILED = "failed"
    REVOKED = "revoked"


class Store(Base):
    """Tenant store model."""
    __tablename__ = "stores"
    
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    owner_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subscription_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("subscriptions.id", ondelete="SET NULL"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )
    # Custom domain
    custom_domain: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True,
    )
    domain_status: Mapped[DomainStatus] = mapped_column(
        Enum(DomainStatus, values_callable=lambda e: [m.value for m in e], name="domain_status", create_constraint=True),
        default=DomainStatus.PENDING,
        nullable=False,
    )
    domain_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    domain_ssl_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Theme & Branding
    theme_config_json: Mapped[dict] = mapped_column(
        JSONB,
        default=lambda: {
            "colors": {"primary": "#2563eb", "secondary": "#64748b", "accent": "#f59e0b"},
            "typography": {"heading": "Inter", "body": "Inter"},
            "border_radius": "md",
            "button_style": "rounded",
        },
        nullable=False,
    )
    # SEO
    seo_json: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    # Store configuration
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="Asia/Kolkata", nullable=False)
    locale: Mapped[str] = mapped_column(String(10), default="en-IN", nullable=False)
    # Status
    is_live: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    maintenance_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Analytics
    total_orders: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_revenue: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # in paise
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
    
    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="owned_stores", lazy="selectin")
    subscription: Mapped[Optional["Subscription"]] = relationship("Subscription", lazy="selectin")
    categories: Mapped[List["Category"]] = relationship(
        "Category",
        back_populates="store",
        lazy="selectin",
    )
    products: Mapped[List["Product"]] = relationship(
        "Product",
        back_populates="store",
        lazy="selectin",
    )
    orders: Mapped[List["Order"]] = relationship(
        "Order",
        back_populates="store",
        lazy="selectin",
    )
    coupons: Mapped[List["Coupon"]] = relationship(
        "Coupon",
        back_populates="store",
        lazy="selectin",
    )
    analytics: Mapped[List["StoreAnalyticsDaily"]] = relationship(
        "StoreAnalyticsDaily",
        back_populates="store",
        lazy="selectin",
    )
    staff: Mapped[List["StoreStaff"]] = relationship(
        "StoreStaff",
        back_populates="store",
        lazy="selectin",
    )
    
    def __repr__(self) -> str:
        return f"<Store(id={self.id}, name={self.name}, slug={self.slug})>"


class StoreStaff(Base):
    """Store team member model."""
    __tablename__ = "store_staff"
    
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    store_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(50), default="staff", nullable=False)
    permissions: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    invited_by: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )
    invited_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    accepted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    
    # Relationships
    store: Mapped["Store"] = relationship("Store", back_populates="staff", lazy="selectin")
    user: Mapped["User"] = relationship("User", back_populates="store_staff_memberships", foreign_keys=[user_id], lazy="selectin")
    inviter: Mapped[Optional["User"]] = relationship("User", foreign_keys=[invited_by], lazy="selectin")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("store_id", "user_id", name="uq_store_staff_store_user"),
    )
    
    def __repr__(self) -> str:
        return f"<StoreStaff(store_id={self.store_id}, user_id={self.user_id}, role={self.role})>"