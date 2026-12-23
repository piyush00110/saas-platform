"""Order schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, EmailStr

from app.models.order import OrderStatus, PaymentStatus, PaymentMode


class OrderAddress(BaseModel):
    """Order address."""
    name: str
    phone: str
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    country: str = "India"


class OrderItem(BaseModel):
    """Order line item."""
    product_id: UUID
    product_name: str
    product_slug: str
    variant_name: Optional[str] = None
    variant_attributes: Dict[str, str] = Field(default_factory=dict)
    quantity: int = Field(..., ge=1)
    price: int = Field(..., ge=0, description="Price in paise")
    total: int = Field(..., ge=0, description="Total in paise")
    image_url: Optional[str] = None


class OrderBase(BaseModel):
    """Base order schema."""
    customer_email: EmailStr
    customer_name: str
    customer_phone: Optional[str] = None
    billing_address: OrderAddress
    shipping_address: OrderAddress
    items: List[OrderItem]
    subtotal: int = Field(..., ge=0)
    discount_amount: int = Field(default=0, ge=0)
    shipping_amount: int = Field(default=0, ge=0)
    tax_amount: int = Field(default=0, ge=0)
    total_amount: int = Field(..., ge=0)
    currency: str = "INR"
    payment_mode: Optional[PaymentMode] = None
    coupon_code: Optional[str] = None
    coupon_discount: int = Field(default=0, ge=0)
    customer_note: Optional[str] = None


class OrderCreate(OrderBase):
    """Order creation request."""
    pass


class OrderUpdate(BaseModel):
    """Order update request (store admin)."""
    order_status: Optional[OrderStatus] = None
    payment_status: Optional[PaymentStatus] = None
    tracking_number: Optional[str] = None
    tracking_url: Optional[str] = None
    internal_note: Optional[str] = None
    note: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    """Order status update."""
    order_status: OrderStatus
    note: Optional[str] = None


class OrderResponse(OrderBase):
    """Order response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    store_id: UUID
    order_number: str
    # Request uses `items`; the ORM model persists the snapshot in `items_json`.
    items: List[OrderItem] = Field(validation_alias="items_json")
    order_status: OrderStatus
    payment_status: PaymentStatus
    payment_id: Optional[str]
    razorpay_order_id: Optional[str]
    razorpay_payment_id: Optional[str]
    tracking_number: Optional[str]
    tracking_url: Optional[str]
    shipped_at: Optional[datetime]
    delivered_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    cancellation_reason: Optional[str]
    internal_note: Optional[str]
    created_at: datetime
    updated_at: datetime


class OrderListResponse(BaseModel):
    """Paginated order list response."""
    orders: List[OrderResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool


class OrderStatusHistoryResponse(BaseModel):
    """Order status history response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    order_id: UUID
    from_status: Optional[OrderStatus]
    to_status: OrderStatus
    changed_by: Optional[UUID]
    note: Optional[str]
    created_at: datetime