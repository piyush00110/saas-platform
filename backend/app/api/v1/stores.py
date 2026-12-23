"""Stores API routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_current_super_admin,
    get_current_store_admin,
    get_store_context,
    get_pagination,
    get_sort,
)
from app.schemas.store import (
    StoreCreate,
    StoreUpdate,
    StoreResponse,
    StoreListResponse,
    SubdomainCheck,
    CustomDomainRequest,
    CustomDomainResponse,
)
from app.schemas.base import PaginationParams, SortParams
from app.services.store_service import StoreService
from app.core.config import get_settings
from app.models.store import DomainStatus


router = APIRouter(prefix="/stores", tags=["Stores"])


@router.post("/", response_model=StoreResponse, status_code=status.HTTP_201_CREATED)
async def create_store(
    data: StoreCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a store for the current user (claim a subdomain)."""
    store_service = StoreService(db)
    return await store_service.create(current_user.user_id, data, current_user.user_id)


@router.get("/me", response_model=StoreResponse)
async def get_my_store(
    store_id: UUID = Depends(get_store_context),
    db: AsyncSession = Depends(get_db),
):
    """Get current user's store."""
    store_service = StoreService(db)
    store = await store_service.get_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    return store


@router.patch("/me", response_model=StoreResponse)
async def update_my_store(
    data: StoreUpdate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update current user's store."""
    store_service = StoreService(db)
    return await store_service.update(store_id, data, current_user.user_id)


@router.post("/me/subdomain/check", response_model=SubdomainCheck)
async def check_subdomain(
    slug: str = Query(..., min_length=3, max_length=63),
    db: AsyncSession = Depends(get_db),
):
    """Check subdomain availability."""
    store_service = StoreService(db)
    return await store_service.check_subdomain(slug.lower())


@router.post("/me/custom-domain", response_model=CustomDomainResponse)
async def request_custom_domain(
    data: CustomDomainRequest,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Request custom domain for store."""
    store_service = StoreService(db)
    store = await store_service.request_custom_domain(store_id, data, current_user.user_id)
    return CustomDomainResponse(
        domain=store.custom_domain or "",
        status=store.domain_status,
        verified_at=store.domain_verified_at,
        ssl_enabled=store.domain_ssl_enabled,
        verification_txt_record=f"shopflow-verify={store.id}",
    )


@router.post("/me/custom-domain/verify")
async def verify_custom_domain(
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Verify custom domain (check DNS)."""
    store_service = StoreService(db)
    store = await store_service.verify_custom_domain(store_id, current_user.user_id)
    return {"status": store.domain_status, "verified_at": store.domain_verified_at}


@router.delete("/me/custom-domain")
async def revoke_custom_domain(
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke custom domain."""
    store_service = StoreService(db)
    await store_service.revoke_custom_domain(store_id, current_user.user_id)
    return {"message": "Custom domain revoked"}


@router.post("/me/activate")
async def activate_store(
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Activate store (make it live)."""
    store_service = StoreService(db)
    store = await store_service.activate_store(store_id, current_user.user_id)
    return {"message": "Store activated", "store_url": f"{store.slug}.{settings.ROOT_DOMAIN}"}


@router.post("/me/staff")
async def add_staff(
    user_email: str,
    role: str = Query("staff", pattern="^(admin|manager|staff)$"),
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add staff member to store."""
    from app.services.user_service import UserService
    user_service = UserService(db)
    user = await user_service.get_by_email(user_email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    store_service = StoreService(db)
    staff = await store_service.add_staff(store_id, user.id, role, invited_by=current_user.user_id)
    return {"message": "Staff member added", "staff_id": str(staff.id)}


# Super Admin routes
@router.get("/", response_model=StoreListResponse)
async def list_stores(
    pagination: PaginationParams = Depends(get_pagination),
    sort: SortParams = Depends(get_sort),
    owner_id: Optional[UUID] = Query(None),
    is_live: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all stores (super admin only)."""
    store_service = StoreService(db)
    result = await store_service.list_stores(pagination, owner_id, is_live, search)
    return StoreListResponse(
        stores=result.items,
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        total_pages=result.total_pages,
        has_next=result.has_next,
        has_prev=result.has_prev,
    )


@router.get("/{store_id}", response_model=StoreResponse)
async def get_store(
    store_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get store by ID (super admin only)."""
    store_service = StoreService(db)
    store = await store_service.get_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    return store


@router.patch("/{store_id}/suspend")
async def suspend_store(
    store_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Suspend store (super admin only)."""
    store_service = StoreService(db)
    store = await store_service.get_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    
    store.is_live = False
    store.maintenance_mode = True
    await db.flush()
    
    return {"message": "Store suspended"}


@router.patch("/{store_id}/activate")
async def admin_activate_store(
    store_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Activate store (super admin only)."""
    store_service = StoreService(db)
    store = await store_service.activate_store(store_id, current_user.user_id)
    return {"message": "Store activated"}


# Import settings
settings = get_settings()