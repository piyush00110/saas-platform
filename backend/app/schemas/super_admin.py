"""Super Admin schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class DashboardStats(BaseModel):
    """Super admin dashboard statistics."""
    total_users: int
    active_users: int
    new_users_today: int
    new_users_this_month: int
    total_stores: int
    active_stores: int
    new_stores_today: int
    total_orders: int
    orders_today: int
    total_revenue: int  # in paise
    revenue_today: int
    mrr: int  # in paise
    arr: int  # in paise
    churned_stores: int
    conversion_rate: float


class UserManagementResponse(BaseModel):
    """User management response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    email: str
    name: str
    role: str
    status: str
    email_verified_at: Optional[datetime]
    last_login_at: Optional[datetime]
    store_count: int
    active_subscription: Optional[str]
    created_at: datetime


class UserManagementListResponse(BaseModel):
    """Paginated user management list."""
    users: List[UserManagementResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool


class StoreManagementResponse(BaseModel):
    """Store management response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    name: str
    slug: str
    custom_domain: Optional[str]
    domain_status: str
    owner_email: str
    owner_name: str
    plan_name: Optional[str]
    subscription_status: Optional[str]
    is_live: bool
    total_orders: int
    total_revenue: int
    created_at: datetime


class StoreManagementListResponse(BaseModel):
    """Paginated store management list."""
    stores: List[StoreManagementResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool


class PlatformSettingsResponse(BaseModel):
    """Platform settings response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    site_name: str
    site_description: Optional[str]
    logo_url: Optional[str]
    favicon_url: Optional[str]
    default_currency: str
    supported_currencies: List[str]
    maintenance_mode: bool
    maintenance_message: Optional[str]
    social_links: Dict[str, Any]
    seo_global: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class PlatformSettingsUpdate(BaseModel):
    """Platform settings update request."""
    site_name: Optional[str] = Field(default=None, max_length=100)
    site_description: Optional[str] = None
    logo_url: Optional[str] = None
    favicon_url: Optional[str] = None
    default_currency: Optional[str] = Field(default=None, pattern="^[A-Z]{3}$")
    supported_currencies: Optional[List[str]] = None
    maintenance_mode: Optional[bool] = None
    maintenance_message: Optional[str] = None
    social_links: Optional[Dict[str, Any]] = None
    seo_global: Optional[Dict[str, Any]] = None


class AuditLogResponse(BaseModel):
    """Audit log response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    actor_id: Optional[UUID]
    actor_role: Optional[str]
    action: str
    entity_type: str
    entity_id: Optional[UUID]
    old_values: Optional[Dict[str, Any]]
    new_values: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    user_agent: Optional[str]
    created_at: datetime


class AuditLogListResponse(BaseModel):
    """Paginated audit log list."""
    logs: List[AuditLogResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool


class SubdomainInfo(BaseModel):
    """Subdomain information."""
    slug: str
    store_name: str
    store_id: UUID
    owner_email: str
    is_live: bool
    created_at: datetime


class CustomDomainInfo(BaseModel):
    """Custom domain information."""
    domain: str
    store_id: UUID
    store_name: str
    status: str
    verified_at: Optional[datetime]
    ssl_enabled: bool