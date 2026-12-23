"""Store schemas."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, HttpUrl, field_validator

from app.models.store import DomainStatus


class StoreThemeConfig(BaseModel):
    """Store theme configuration."""
    colors: Dict[str, str] = Field(
        default_factory=lambda: {
            "primary": "#2563eb",
            "secondary": "#64748b",
            "accent": "#f59e0b",
        }
    )
    typography: Dict[str, str] = Field(
        default_factory=lambda: {
            "heading": "Inter",
            "body": "Inter",
        }
    )
    border_radius: str = Field(default="md", pattern="^(none|sm|md|lg|full)$")
    button_style: str = Field(default="rounded", pattern="^(rounded|square|pill)$")


class StoreSEOConfig(BaseModel):
    """Store SEO configuration."""
    meta_title: Optional[str] = Field(default=None, max_length=60)
    meta_description: Optional[str] = Field(default=None, max_length=160)
    og_title: Optional[str] = Field(default=None, max_length=60)
    og_description: Optional[str] = Field(default=None, max_length=160)
    og_image: Optional[HttpUrl] = None
    twitter_card: Optional[str] = Field(default="summary_large_image")
    canonical_url: Optional[HttpUrl] = None
    robots: Optional[str] = Field(default="index, follow")
    structured_data: Optional[Dict[str, Any]] = None


class StoreBase(BaseModel):
    """Base store schema."""
    name: str = Field(..., min_length=2, max_length=100)
    slug: str = Field(..., min_length=3, max_length=63, pattern=r"^[a-z0-9]([a-z0-9-]{1,61}[a-z0-9])?$")
    theme_config_json: StoreThemeConfig = Field(default_factory=StoreThemeConfig)
    seo_json: StoreSEOConfig = Field(default_factory=StoreSEOConfig)
    currency: str = Field(default="INR", pattern="^[A-Z]{3}$")
    timezone: str = Field(default="Asia/Kolkata", max_length=50)
    locale: str = Field(default="en-IN", max_length=10)


class StoreCreate(StoreBase):
    """Store creation request."""
    pass


class StoreUpdate(BaseModel):
    """Store update request."""
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    theme_config_json: Optional[StoreThemeConfig] = None
    seo_json: Optional[StoreSEOConfig] = None
    currency: Optional[str] = Field(default=None, pattern="^[A-Z]{3}$")
    timezone: Optional[str] = Field(default=None, max_length=50)
    locale: Optional[str] = Field(default=None, max_length=10)
    maintenance_mode: Optional[bool] = None


class StoreResponse(StoreBase):
    """Store response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    owner_id: UUID
    subscription_id: Optional[UUID]
    custom_domain: Optional[str]
    domain_status: DomainStatus
    domain_verified_at: Optional[datetime]
    domain_ssl_enabled: bool
    is_live: bool
    maintenance_mode: bool
    total_orders: int
    total_revenue: int  # in paise
    created_at: datetime
    updated_at: datetime


class StoreListResponse(BaseModel):
    """Paginated store list response."""
    stores: List[StoreResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool


class SubdomainCheck(BaseModel):
    """Subdomain availability check."""
    slug: str
    available: bool
    reserved: bool = False


class CustomDomainRequest(BaseModel):
    """Custom domain request."""
    domain: str = Field(..., pattern=r"^([a-z0-9]+(-[a-z0-9]+)*\.)+[a-z]{2,}$")

    @field_validator("domain", mode="before")
    @classmethod
    def normalize_domain(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip().lower()
            if value.startswith("https://"):
                value = value[len("https://"):]
            elif value.startswith("http://"):
                value = value[len("http://"):]
            value = value.rstrip("/")
        return value

    @property
    def normalized_domain(self) -> str:
        return self.domain.lower().strip()


class CustomDomainResponse(BaseModel):
    """Custom domain response."""
    domain: str
    status: DomainStatus
    verified_at: Optional[datetime]
    ssl_enabled: bool
    verification_txt_record: Optional[str] = None  # For DNS verification