"""Users API routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_current_super_admin,
    get_current_store_admin,
    get_pagination,
    get_sort,
)
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserListResponse
from app.schemas.base import PaginationParams, SortParams
from app.services.user_service import UserService
from app.core.security import create_access_token
from app.models.user import UserRole, UserStatus


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_my_profile(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user profile."""
    user_service = UserService(db)
    user = await user_service.get_by_id_with_relations(current_user.user_id)
    return user


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    data: UserUpdate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update current user profile."""
    user_service = UserService(db)
    # Users can only update their own profile (not role/status)
    safe_data = UserUpdate(
        **data.model_dump(exclude_unset=True, exclude={"role", "status"})
    )
    return await user_service.update(current_user.user_id, safe_data, current_user.user_id)


# Super Admin only routes
@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreate,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new user (super admin only)."""
    user_service = UserService(db)
    return await user_service.create(data, current_user.user_id)


@router.get("/", response_model=UserListResponse)
async def list_users(
    pagination: PaginationParams = Depends(get_pagination),
    sort: SortParams = Depends(get_sort),
    role: Optional[UserRole] = Query(None),
    status: Optional[UserStatus] = Query(None),
    search: Optional[str] = Query(None),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all users (super admin only)."""
    user_service = UserService(db)
    result = await user_service.list_users(pagination, role, status, search)
    return UserListResponse(
        users=result.items,
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        total_pages=result.total_pages,
        has_next=result.has_next,
        has_prev=result.has_prev,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get user by ID (super admin only)."""
    user_service = UserService(db)
    user = await user_service.get_by_id_with_relations(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    data: UserUpdate,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update user (super admin only)."""
    user_service = UserService(db)
    return await user_service.update(user_id, data, current_user.user_id)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete user (super admin only)."""
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    
    user_service = UserService(db)
    await user_service.delete(user_id, current_user.user_id)


@router.post("/{user_id}/impersonate")
async def impersonate_user(
    user_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Generate impersonation token for user (super admin only)."""
    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.role == UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=400, detail="Cannot impersonate super admin")
    
    # Get store_id if store_admin
    store_id = None
    if user.role == UserRole.STORE_ADMIN:
        from app.services.store_service import StoreService
        store_service = StoreService(db)
        stores = await store_service.get_by_owner(user.id)
        if stores:
            store_id = stores[0].id
    
    access_token = create_access_token(
        subject=user.id,
        role=user.role.value,
        store_id=store_id,
    )
    
    return {"access_token": access_token, "token_type": "bearer"}