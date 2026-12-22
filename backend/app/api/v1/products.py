"""Products API routes."""
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_current_store_admin,
    get_store_context,
    get_pagination,
    get_sort,
)
from app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse,
    ProductVariant,
    ProductImageResponse,
)
from app.schemas.base import PaginationParams, SortParams, PaginatedResponse
from app.services.product_service import ProductService


router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=PaginatedResponse[ProductResponse])
async def list_products(
    pagination: PaginationParams = Depends(get_pagination),
    sort: SortParams = Depends(get_sort),
    category_id: Optional[UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    is_featured: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    low_stock: bool = Query(False),
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List products for store."""
    product_service = ProductService(db)
    return await product_service.list_products(
        store_id, pagination, category_id, is_active, is_featured, search, low_stock
    )


@router.get("/public", response_model=PaginatedResponse[ProductResponse])
async def list_public_products(
    pagination: PaginationParams = Depends(get_pagination),
    sort: SortParams = Depends(get_sort),
    category_id: Optional[UUID] = Query(None),
    search: Optional[str] = Query(None),
    min_price: Optional[int] = Query(None, ge=0),
    max_price: Optional[int] = Query(None, ge=0),
    store_id: UUID = Depends(get_store_context),
    db: AsyncSession = Depends(get_db),
):
    """List public products for storefront (no auth required)."""
    product_service = ProductService(db)
    return await product_service.get_public_products(
        store_id, pagination, category_id, search, min_price, max_price,
        sort.sort_by or "created_at", sort.sort_order
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: UUID,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get product by ID."""
    product_service = ProductService(db)
    product = await product_service.get_by_id(product_id, store_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.get("/slug/{slug}", response_model=ProductResponse)
async def get_product_by_slug(
    slug: str,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get product by slug."""
    product_service = ProductService(db)
    product = await product_service.get_by_slug(store_id, slug)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new product."""
    product_service = ProductService(db)
    return await product_service.create(store_id, data, current_user.user_id)


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: UUID,
    data: ProductUpdate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update product."""
    product_service = ProductService(db)
    return await product_service.update(product_id, store_id, data, current_user.user_id)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: UUID,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete product."""
    product_service = ProductService(db)
    await product_service.delete(product_id, store_id, current_user.user_id)


@router.post("/{product_id}/inventory")
async def update_inventory(
    product_id: UUID,
    quantity_change: int = Query(..., description="Positive to add, negative to subtract"),
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update product inventory."""
    product_service = ProductService(db)
    product = await product_service.update_inventory(product_id, store_id, quantity_change, current_user.user_id)
    return {"product_id": str(product.id), "quantity": product.quantity}


@router.post("/{product_id}/images", response_model=ProductImageResponse)
async def add_product_image(
    product_id: UUID,
    url: str,
    alt_text: Optional[str] = None,
    is_primary: bool = False,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Add image to product."""
    product_service = ProductService(db)
    return await product_service.add_image(
        product_id, store_id, url, alt_text, is_primary, current_user.user_id
    )


@router.post("/{product_id}/images/upload", response_model=ProductImageResponse)
async def upload_product_image(
    product_id: UUID,
    file: UploadFile = File(...),
    alt_text: Optional[str] = None,
    is_primary: bool = False,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Upload image for product (uploads to storage provider)."""
    # In production, upload to S3/Supabase/Cloudinary and return URL
    # For now, return placeholder
    raise HTTPException(status_code=501, detail="File upload not implemented. Use /images endpoint with URL.")