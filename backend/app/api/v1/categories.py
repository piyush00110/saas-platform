"""Categories API routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_current_store_admin,
    get_store_context,
    get_pagination,
    get_sort,
)
from app.schemas.product import CategoryCreate, CategoryUpdate, CategoryResponse
from app.schemas.base import PaginationParams, SortParams, PaginatedResponse
from app.services.category_service import CategoryService


router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("/", response_model=PaginatedResponse[CategoryResponse])
async def list_categories(
    pagination: PaginationParams = Depends(get_pagination),
    sort: SortParams = Depends(get_sort),
    parent_id: Optional[UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List categories for store."""
    cat_service = CategoryService(db)
    return await cat_service.list_categories(store_id, pagination, parent_id, is_active, search)


@router.get("/tree")
async def get_category_tree(
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get full category tree for store."""
    cat_service = CategoryService(db)
    categories = await cat_service.get_tree(store_id)
    return {"categories": categories}


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: UUID,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get category by ID."""
    cat_service = CategoryService(db)
    category = await cat_service.get_by_id(category_id, store_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: CategoryCreate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new category."""
    cat_service = CategoryService(db)
    return await cat_service.create(store_id, data, current_user.user_id)


@router.patch("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: UUID,
    data: CategoryUpdate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update category."""
    cat_service = CategoryService(db)
    return await cat_service.update(category_id, store_id, data, current_user.user_id)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: UUID,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete category."""
    cat_service = CategoryService(db)
    await cat_service.delete(category_id, store_id, current_user.user_id)