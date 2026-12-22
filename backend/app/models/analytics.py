"""Analytics models."""
from datetime import date, datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Date,
    DateTime,
    Integer,
    BigInteger,
    Numeric,
    ForeignKey,
    Index,
    func,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.database import Base


class StoreAnalyticsDaily(Base):
    """Daily store analytics aggregates."""
    __tablename__ = "store_analytics_daily"
    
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
    date: Mapped[date] = mapped_column(Date, nullable=False)
    visitors: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sessions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pageviews: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    orders_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    revenue: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # in paise
    conversion_rate: Mapped[Optional[float]] = mapped_column(Numeric(5, 4), nullable=True)
    avg_order_value: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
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
    store: Mapped["Store"] = relationship("Store", back_populates="analytics", lazy="selectin")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("store_id", "date", name="uq_store_analytics_daily"),
        Index("ix_store_analytics_store_date", "store_id", "date"),
    )
    
    def __repr__(self) -> str:
        return f"<StoreAnalyticsDaily(store_id={self.store_id}, date={self.date})>"


class PlatformAnalyticsDaily(Base):
    """Daily platform analytics aggregates."""
    __tablename__ = "platform_analytics_daily"
    
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    date: Mapped[date] = mapped_column(Date, unique=True, nullable=False)
    total_users: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    new_users: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    active_stores: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    new_stores: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_orders: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_revenue: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # in paise
    mrr: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # in paise
    arr: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)  # in paise
    churned_stores: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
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
        return f"<PlatformAnalyticsDaily(date={self.date}, revenue={self.total_revenue})>"