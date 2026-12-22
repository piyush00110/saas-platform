"""Schemas package initialization."""
# Base schemas
from app.schemas.base import (
    BaseSchema,
    TimestampMixin,
    IDMixin,
    PaginatedResponse,
    PaginationParams,
    SortParams,
    FilterParams,
    ErrorResponse,
    SuccessResponse,
)

# Auth schemas
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    TokenResponse,
    RefreshTokenRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    EmailVerificationRequest,
)

# User schemas
from app.schemas.user import (
    UserBase,
    UserCreate,
    UserUpdate,
    UserResponse,
    UserListResponse,
)

# Plan schemas
from app.schemas.plan import (
    PlanBase,
    PlanCreate,
    PlanUpdate,
    PlanResponse,
    PlanListResponse,
)

# Store schemas
from app.schemas.store import (
    StoreBase,
    StoreCreate,
    StoreUpdate,
    StoreResponse,
    StoreListResponse,
    StoreThemeConfig,
    StoreSEOConfig,
    SubdomainCheck,
    CustomDomainRequest,
)

# Product schemas
from app.schemas.product import (
    CategoryBase,
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    ProductBase,
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse,
    ProductVariant,
    ProductImageResponse,
)

# Order schemas
from app.schemas.order import (
    OrderBase,
    OrderCreate,
    OrderUpdate,
    OrderResponse,
    OrderListResponse,
    OrderStatusUpdate,
    OrderItem,
)

# Payment schemas
from app.schemas.payment import (
    PaymentIntentCreate,
    PaymentIntentResponse,
    RazorpayOrderCreate,
    RazorpayOrderResponse,
    RazorpayWebhookPayload,
    SubscriptionCreate,
    SubscriptionResponse,
    CouponCreate,
    CouponUpdate,
    CouponResponse,
    CouponValidate,
)

# Super Admin schemas
from app.schemas.super_admin import (
    DashboardStats,
    UserManagementResponse,
    StoreManagementResponse,
    PlatformSettingsResponse,
    PlatformSettingsUpdate,
    AuditLogResponse,
)

__all__ = [
    # Base
    "BaseSchema",
    "TimestampMixin",
    "IDMixin",
    "PaginatedResponse",
    "PaginationParams",
    "SortParams",
    "FilterParams",
    "ErrorResponse",
    "SuccessResponse",
    # Auth
    "UserRegister",
    "UserLogin",
    "TokenResponse",
    "RefreshTokenRequest",
    "PasswordResetRequest",
    "PasswordResetConfirm",
    "EmailVerificationRequest",
    # User
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserListResponse",
    # Plan
    "PlanBase",
    "PlanCreate",
    "PlanUpdate",
    "PlanResponse",
    "PlanListResponse",
    # Store
    "StoreBase",
    "StoreCreate",
    "StoreUpdate",
    "StoreResponse",
    "StoreListResponse",
    "StoreThemeConfig",
    "StoreSEOConfig",
    "SubdomainCheck",
    "CustomDomainRequest",
    # Product
    "CategoryBase",
    "CategoryCreate",
    "CategoryUpdate",
    "CategoryResponse",
    "ProductBase",
    "ProductCreate",
    "ProductUpdate",
    "ProductResponse",
    "ProductListResponse",
    "ProductVariant",
    "ProductImageResponse",
    # Order
    "OrderBase",
    "OrderCreate",
    "OrderUpdate",
    "OrderResponse",
    "OrderListResponse",
    "OrderStatusUpdate",
    "OrderItem",
    # Payment
    "PaymentIntentCreate",
    "PaymentIntentResponse",
    "RazorpayOrderCreate",
    "RazorpayOrderResponse",
    "RazorpayWebhookPayload",
    "SubscriptionCreate",
    "SubscriptionResponse",
    "CouponCreate",
    "CouponUpdate",
    "CouponResponse",
    "CouponValidate",
    # Super Admin
    "DashboardStats",
    "UserManagementResponse",
    "StoreManagementResponse",
    "PlatformSettingsResponse",
    "PlatformSettingsUpdate",
    "AuditLogResponse",
]