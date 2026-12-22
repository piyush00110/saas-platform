"""Plan schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from app.models.plan import PlanBillingCycle


class PlanBase(BaseModel):
    """Base plan schema."""
    name: str = Field(..., min_length=2, max_length=100)
    slug: str = Field(..., min_length=2, max_length=50, pattern=r"^[a-z0-9-]+$")
    description: Optional[str] = None
    price_inr: int = Field(..., ge=0, description="Price in paise (INR)")
    billing_cycle: PlanBillingCycle = PlanBillingCycle.MONTHLY
    max_products: int = Field(default=100, ge=0)
    max_storage_mb: int = Field(default=1024, ge=0)
    max_orders_per_month: int = Field(default=1000, ge=0)
    max_staff_accounts: int = Field(default=5, ge=1)
    features_json: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    is_popular: bool = False
    sort_order: int = Field(default=0, ge=0)
    trial_days: int = Field(default=14, ge=0)


class PlanCreate(PlanBase):
    """Plan creation request."""
    pass


class PlanUpdate(BaseModel):
    """Plan update request."""
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = None
    price_inr: Optional[int] = Field(default=None, ge=0)
    billing_cycle: Optional[PlanBillingCycle] = None
    max_products: Optional[int] = Field(default=None, ge=0)
    max_storage_mb: Optional[int] = Field(default=None, ge=0)
    max_orders_per_month: Optional[int] = Field(default=None, ge=0)
    max_staff_accounts: Optional[int] = Field(default=None, ge=1)
    features_json: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    is_popular: Optional[bool] = None
    sort_order: Optional[int] = Field(default=None, ge=0)
    trial_days: Optional[int] = Field(default=None, ge=0)


class PlanResponse(PlanBase):
    """Plan response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    created_at: datetime
    updated_at: datetime


class PlanListResponse(BaseModel):
    """Paginated plan list response."""
    plans: List[PlanResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool