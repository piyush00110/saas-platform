"""Plan model."""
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
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.types import GUID as PG_UUID, JSONType as JSONB

from app.core.database import Base


class PlanBillingCycle(str, enum.Enum):
    MONTHLY = "monthly"
    YEARLY = "yearly"


class Plan(Base):
    """Subscription plan model."""
    __tablename__ = "plans"
    
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    price_inr: Mapped[int] = mapped_column(Integer, nullable=False)  # in paise
    billing_cycle: Mapped[PlanBillingCycle] = mapped_column(
        Enum(PlanBillingCycle, values_callable=lambda e: [m.value for m in e], name="plan_billing_cycle", create_constraint=True),
        default=PlanBillingCycle.MONTHLY,
        nullable=False,
    )
    # Limits
    max_products: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    max_storage_mb: Mapped[int] = mapped_column(Integer, default=1024, nullable=False)
    max_orders_per_month: Mapped[int] = mapped_column(Integer, default=1000, nullable=False)
    max_staff_accounts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    # Features (JSON)
    features_json: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_popular: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    trial_days: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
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
    subscriptions: Mapped[List["Subscription"]] = relationship(
        "Subscription",
        back_populates="plan",
        lazy="selectin",
    )
    
    def __repr__(self) -> str:
        return f"<Plan(id={self.id}, name={self.name}, price={self.price_inr})>"