"""Models package initialization."""
# Import all models to register with SQLAlchemy
from app.models.user import User
from app.models.plan import Plan
from app.models.subscription import Subscription
from app.models.store import Store, StoreStaff
from app.models.category import Category
from app.models.product import Product, ProductImage
from app.models.order import Order, OrderStatusHistory
from app.models.payment import PlatformPayment
from app.models.coupon import Coupon, CouponUsage
from app.models.analytics import StoreAnalyticsDaily, PlatformAnalyticsDaily
from app.models.audit import AuditLog
from app.models.settings import PlatformSettings, ReservedSlug

__all__ = [
    "User",
    "Plan",
    "Subscription",
    "Store",
    "StoreStaff",
    "Category",
    "Product",
    "ProductImage",
    "Order",
    "OrderStatusHistory",
    "PlatformPayment",
    "Coupon",
    "CouponUsage",
    "StoreAnalyticsDaily",
    "PlatformAnalyticsDaily",
    "AuditLog",
    "PlatformSettings",
    "ReservedSlug",
]