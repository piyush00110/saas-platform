"""Payment schemas."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from app.models.payment import PaymentStatus


class PaymentIntentCreate(BaseModel):
    """Create payment intent."""
    amount: int = Field(..., ge=1, description="Amount in paise")
    currency: str = Field(default="INR", pattern="^[A-Z]{3}$")
    order_id: Optional[UUID] = None
    subscription_id: Optional[UUID] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_name: Optional[str] = None
    notes: Optional[Dict[str, str]] = None


class PaymentIntentResponse(BaseModel):
    """Payment intent response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    amount: int
    currency: str
    status: PaymentStatus
    provider: str
    provider_order_id: Optional[str]
    provider_payment_id: Optional[str]
    created_at: datetime


class RazorpayOrderCreate(BaseModel):
    """Create Razorpay order."""
    amount: int = Field(..., ge=1, description="Amount in paise")
    currency: str = Field(default="INR", pattern="^[A-Z]{3}$")
    receipt: Optional[str] = None
    notes: Optional[Dict[str, str]] = None


class RazorpayOrderResponse(BaseModel):
    """Razorpay order response."""
    id: str
    entity: str
    amount: int
    amount_paid: int
    amount_due: int
    currency: str
    receipt: Optional[str]
    status: str
    attempts: int
    created_at: int


class RazorpayWebhookPayload(BaseModel):
    """Razorpay webhook payload."""
    event: str
    payload: Dict[str, Any]
    created_at: int


class SubscriptionCreate(BaseModel):
    """Create subscription."""
    plan_id: UUID
    payment_method: str = "razorpay"
    trial_days: Optional[int] = None


class SubscriptionResponse(BaseModel):
    """Subscription response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    plan_id: UUID
    status: str
    current_period_start: datetime
    current_period_end: datetime
    trial_end: Optional[datetime]
    cancelled_at: Optional[datetime]
    cancel_at_period_end: bool
    provider_subscription_id: Optional[str]
    products_used: int
    storage_used_mb: int
    orders_this_month: int
    staff_count: int
    created_at: datetime
    updated_at: datetime


class CouponBase(BaseModel):
    """Base coupon schema."""
    code: str = Field(..., min_length=3, max_length=50, pattern=r"^[A-Z0-9_-]+$")
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    discount_type: str = Field(..., pattern="^(percentage|fixed_amount)$")
    discount_value: int = Field(..., ge=1)
    min_order_amount: int = Field(default=0, ge=0)
    max_discount_amount: Optional[int] = Field(default=None, ge=1)
    usage_limit: Optional[int] = Field(default=None, ge=1)
    per_customer_limit: int = Field(default=1, ge=1)
    starts_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_active: bool = True
    applicable_products: List[UUID] = Field(default_factory=list)
    applicable_categories: List[UUID] = Field(default_factory=list)


class CouponCreate(CouponBase):
    """Coupon creation request."""
    pass


class CouponUpdate(BaseModel):
    """Coupon update request."""
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = None
    discount_type: Optional[str] = Field(default=None, pattern="^(percentage|fixed_amount)$")
    discount_value: Optional[int] = Field(default=None, ge=1)
    min_order_amount: Optional[int] = Field(default=None, ge=0)
    max_discount_amount: Optional[int] = Field(default=None, ge=1)
    usage_limit: Optional[int] = Field(default=None, ge=1)
    per_customer_limit: Optional[int] = Field(default=None, ge=1)
    expires_at: Optional[datetime] = None
    is_active: Optional[bool] = None
    applicable_products: Optional[List[UUID]] = None
    applicable_categories: Optional[List[UUID]] = None


class CouponResponse(CouponBase):
    """Coupon response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    store_id: Optional[UUID]
    usage_count: int
    created_at: datetime
    updated_at: datetime


class CouponListResponse(BaseModel):
    """Paginated coupon list response."""
    coupons: List[CouponResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool


class CouponValidate(BaseModel):
    """Coupon validation request."""
    code: str
    cart_total: int = Field(..., ge=0)
    product_ids: List[UUID] = Field(default_factory=list)
    category_ids: List[UUID] = Field(default_factory=list)


class CouponValidateResponse(BaseModel):
    """Coupon validation response."""
    valid: bool
    coupon: Optional[CouponResponse] = None
    discount_amount: int = 0
    error: Optional[str] = None