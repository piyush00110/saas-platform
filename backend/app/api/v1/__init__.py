"""API v1 package initialization."""
from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.plans import router as plans_router
from app.api.v1.stores import router as stores_router
from app.api.v1.categories import router as categories_router
from app.api.v1.products import router as products_router
from app.api.v1.orders import router as orders_router
from app.api.v1.payments import router as payments_router
from app.api.v1.coupons import router as coupons_router
from app.api.v1.super_admin import router as super_admin_router
from app.api.v1.webhooks import router as webhooks_router

__all__ = [
    "auth_router",
    "users_router",
    "plans_router",
    "stores_router",
    "categories_router",
    "products_router",
    "orders_router",
    "payments_router",
    "coupons_router",
    "super_admin_router",
    "webhooks_router",
]