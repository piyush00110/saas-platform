"""Product and category schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, HttpUrl


class ProductVariant(BaseModel):
    """Product variant."""
    name: str = Field(..., max_length=100)  # e.g., "Size: M, Color: Red"
    sku: Optional[str] = Field(default=None, max_length=100)
    price: int = Field(..., ge=0, description="Price in paise")
    compare_at_price: Optional[int] = Field(default=None, ge=0)
    quantity: int = Field(default=0, ge=0)
    attributes: Dict[str, str] = Field(default_factory=dict)  # e.g., {"size": "M", "color": "Red"}
    image_url: Optional[HttpUrl] = None
    is_active: bool = True


class CategoryBase(BaseModel):
    """Base category schema."""
    name: str = Field(..., min_length=2, max_length=100)
    slug: str = Field(..., min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    description: Optional[str] = None
    image_url: Optional[HttpUrl] = None
    parent_id: Optional[UUID] = None
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True
    seo_json: Dict[str, Any] = Field(default_factory=dict)


class CategoryCreate(CategoryBase):
    """Category creation request."""
    pass


class CategoryUpdate(BaseModel):
    """Category update request."""
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    slug: Optional[str] = Field(default=None, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    description: Optional[str] = None
    image_url: Optional[HttpUrl] = None
    parent_id: Optional[UUID] = None
    sort_order: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None
    seo_json: Optional[Dict[str, Any]] = None


class CategoryResponse(CategoryBase):
    """Category response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    store_id: UUID
    created_at: datetime
    updated_at: datetime


class ProductBase(BaseModel):
    """Base product schema."""
    name: str = Field(..., min_length=2, max_length=255)
    slug: str = Field(..., min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    description: Optional[str] = None
    short_description: Optional[str] = None
    price: int = Field(..., ge=0, description="Price in paise")
    compare_at_price: Optional[int] = Field(default=None, ge=0)
    cost_price: Optional[int] = Field(default=None, ge=0)
    sku: Optional[str] = Field(default=None, max_length=100)
    barcode: Optional[str] = Field(default=None, max_length=100)
    track_inventory: bool = True
    quantity: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=10, ge=0)
    allow_backorder: bool = False
    variants_json: List[ProductVariant] = Field(default_factory=list)
    images_json: List[HttpUrl] = Field(default_factory=list)
    category_id: Optional[UUID] = None
    is_active: bool = True
    is_featured: bool = False
    seo_json: Dict[str, Any] = Field(default_factory=dict)


class ProductCreate(ProductBase):
    """Product creation request."""
    pass


class ProductUpdate(BaseModel):
    """Product update request."""
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    slug: Optional[str] = Field(default=None, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    description: Optional[str] = None
    short_description: Optional[str] = None
    price: Optional[int] = Field(default=None, ge=0)
    compare_at_price: Optional[int] = Field(default=None, ge=0)
    cost_price: Optional[int] = Field(default=None, ge=0)
    sku: Optional[str] = Field(default=None, max_length=100)
    barcode: Optional[str] = Field(default=None, max_length=100)
    track_inventory: Optional[bool] = None
    quantity: Optional[int] = Field(default=None, ge=0)
    low_stock_threshold: Optional[int] = Field(default=None, ge=0)
    allow_backorder: Optional[bool] = None
    variants_json: Optional[List[ProductVariant]] = None
    images_json: Optional[List[HttpUrl]] = None
    category_id: Optional[UUID] = None
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None
    seo_json: Optional[Dict[str, Any]] = None


class ProductResponse(ProductBase):
    """Product response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    store_id: UUID
    published_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class ProductListResponse(BaseModel):
    """Paginated product list response."""
    products: List[ProductResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool


class ProductImageResponse(BaseModel):
    """Product image response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    product_id: UUID
    url: str
    alt_text: Optional[str]
    sort_order: int
    is_primary: bool
    created_at: datetime