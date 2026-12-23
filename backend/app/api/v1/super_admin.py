"""Super Admin API routes."""
from typing import Optional
from uuid import UUID
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.dependencies import get_current_super_admin, get_pagination
from app.schemas.super_admin import (
    DashboardStats,
    UserManagementResponse,
    UserManagementListResponse,
    StoreManagementResponse,
    StoreManagementListResponse,
    PlatformSettingsResponse,
    PlatformSettingsUpdate,
    AuditLogResponse,
    AuditLogListResponse,
    SubdomainInfo,
    CustomDomainInfo,
)
from app.schemas.base import PaginationParams, PaginatedResponse
from app.services.user_service import UserService
from app.services.store_service import StoreService
from app.services.settings_service import SettingsService
from app.services.audit_service import AuditService
from app.services.analytics_service import AnalyticsService
from app.models.user import User, UserRole, UserStatus
from app.models.store import Store, DomainStatus
from app.models.settings import ReservedSlug


router = APIRouter(prefix="/super-admin", tags=["Super Admin"])


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get super admin dashboard statistics."""
    analytics = AnalyticsService(db)
    return await analytics.get_platform_summary()


@router.get("/analytics/daily")
async def get_daily_analytics(
    days: int = Query(30, ge=1, le=365),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get daily platform analytics."""
    analytics = AnalyticsService(db)
    data = await analytics.get_platform_analytics(days)
    return {
        "analytics": [
            {
                "date": a.date.isoformat(),
                "total_users": a.total_users,
                "new_users": a.new_users,
                "active_stores": a.active_stores,
                "new_stores": a.new_stores,
                "total_orders": a.total_orders,
                "total_revenue": a.total_revenue,
                "mrr": a.mrr,
                "arr": a.arr,
                "churned_stores": a.churned_stores,
            }
            for a in data
        ]
    }


# User Management
@router.get("/users", response_model=UserManagementListResponse)
async def list_users(
    pagination: PaginationParams = Depends(get_pagination),
    role: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all users with pagination and filters."""
    user_service = UserService(db)
    
    # Build query
    query = select(User)
    
    if role:
        query = query.where(User.role == UserRole(role))
    if status:
        query = query.where(User.status == UserStatus(status))
    if search:
        search_term = f"%{search}%"
        query = query.where(
            User.email.ilike(search_term) | User.name.ilike(search_term)
        )
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0
    
    # Apply pagination
    query = query.order_by(User.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.per_page)
    
    result = await db.execute(query)
    users = result.scalars().all()
    
    # Get store counts and active subscription for each user
    user_responses = []
    for user in users:
        from app.services.store_service import StoreService
        from app.services.subscription_service import SubscriptionService
        
        store_service = StoreService(db)
        sub_service = SubscriptionService(db)
        
        stores = await store_service.get_by_owner(user.id)
        active_sub = await sub_service.get_active_by_user(user.id)
        
        user_responses.append(UserManagementResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role.value,
            status=user.status.value,
            email_verified_at=user.email_verified_at,
            last_login_at=user.last_login_at,
            store_count=len(stores),
            active_subscription=active_sub.plan.name if active_sub else None,
            created_at=user.created_at,
        ))
    
    return UserManagementListResponse(
        users=user_responses,
        total=total,
        page=pagination.page,
        per_page=pagination.per_page,
        total_pages=(total + pagination.per_page - 1) // pagination.per_page,
        has_next=pagination.page < (total + pagination.per_page - 1) // pagination.per_page,
        has_prev=pagination.page > 1,
    )


@router.get("/users/{user_id}", response_model=UserManagementResponse)
async def get_user(
    user_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get user details."""
    user_service = UserService(db)
    user = await user_service.get_by_id_with_relations(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    from app.services.store_service import StoreService
    from app.services.subscription_service import SubscriptionService
    
    store_service = StoreService(db)
    sub_service = SubscriptionService(db)
    
    stores = await store_service.get_by_owner(user.id)
    active_sub = await sub_service.get_active_by_user(user.id)
    
    return UserManagementResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role.value,
        status=user.status.value,
        email_verified_at=user.email_verified_at,
        last_login_at=user.last_login_at,
        store_count=len(stores),
        active_subscription=active_sub.plan.name if active_sub else None,
        created_at=user.created_at,
    )


@router.patch("/users/{user_id}/status")
async def update_user_status(
    user_id: UUID,
    status: str = Query(..., pattern="^(active|suspended|banned)$"),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update user status."""
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="Cannot modify your own status")
    
    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.status = UserStatus(status)
    user.updated_at = datetime.utcnow()
    await db.flush()
    
    return {"message": f"User status updated to {status}"}


@router.post("/users/{user_id}/extend-subscription")
async def extend_subscription(
    user_id: UUID,
    days: int = Query(..., ge=1, le=365),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Extend user's subscription."""
    from app.services.subscription_service import SubscriptionService
    sub_service = SubscriptionService(db)
    
    subscription = await sub_service.get_active_by_user(user_id)
    if not subscription:
        raise HTTPException(status_code=404, detail="No active subscription")
    
    subscription.current_period_end += timedelta(days=days)
    subscription.updated_at = datetime.utcnow()
    await db.flush()
    
    return {"message": f"Subscription extended by {days} days"}


# Store Management
@router.get("/stores", response_model=StoreManagementListResponse)
async def list_stores(
    pagination: PaginationParams = Depends(get_pagination),
    is_live: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all stores."""
    store_service = StoreService(db)
    result = await store_service.list_stores(pagination, is_live=is_live, search=search)
    
    # Enrich with owner info
    store_responses = []
    for store in result.items:
        owner = store.owner
        store_responses.append(StoreManagementResponse(
            id=store.id,
            name=store.name,
            slug=store.slug,
            custom_domain=store.custom_domain,
            domain_status=store.domain_status.value,
            owner_email=owner.email,
            owner_name=owner.name,
            plan_name=store.subscription.plan.name if (store.subscription and store.subscription.plan) else None,
            subscription_status=store.subscription.status.value if store.subscription else None,
            is_live=store.is_live,
            total_orders=store.total_orders,
            total_revenue=store.total_revenue,
            created_at=store.created_at,
        ))
    
    return StoreManagementListResponse(
        stores=store_responses,
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        total_pages=result.total_pages,
        has_next=result.has_next,
        has_prev=result.has_prev,
    )


@router.patch("/stores/{store_id}/suspend")
async def suspend_store(
    store_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Suspend store."""
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    
    store.is_live = False
    store.maintenance_mode = True
    await db.flush()
    
    return {"message": "Store suspended"}


@router.patch("/stores/{store_id}/activate")
async def activate_store(
    store_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Activate store."""
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    
    store.is_live = True
    store.maintenance_mode = False
    await db.flush()
    
    return {"message": "Store activated"}


@router.get("/stores/{store_id}/impersonate")
async def impersonate_store_admin(
    store_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Impersonate store admin."""
    store = await db.get(Store, store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    
    from app.core.security import create_access_token
    access_token = create_access_token(
        subject=store.owner_id,
        role="store_admin",
        store_id=store_id,
    )
    
    return {"access_token": access_token, "token_type": "bearer"}


# Subdomain & Domain Management
@router.get("/subdomains")
async def list_subdomains(
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all subdomains."""
    result = await db.execute(
        select(Store).where(Store.slug.is_not(None))
    )
    stores = result.scalars().all()
    
    return {
        "subdomains": [
            SubdomainInfo(
                slug=store.slug,
                store_name=store.name,
                store_id=store.id,
                owner_email=store.owner.email,
                is_live=store.is_live,
                created_at=store.created_at,
            )
            for store in stores
        ]
    }


@router.get("/custom-domains")
async def list_custom_domains(
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all custom domains."""
    result = await db.execute(
        select(Store).where(Store.custom_domain.is_not(None))
    )
    stores = result.scalars().all()
    
    return {
        "domains": [
            CustomDomainInfo(
                domain=store.custom_domain,
                store_id=store.id,
                store_name=store.name,
                status=store.domain_status.value,
                verified_at=store.domain_verified_at,
                ssl_enabled=store.domain_ssl_enabled,
            )
            for store in stores
        ]
    }


@router.post("/custom-domains/{store_id}/verify")
async def admin_verify_custom_domain(
    store_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Manually verify custom domain."""
    store = await db.get(Store, store_id)
    if not store or not store.custom_domain:
        raise HTTPException(status_code=404, detail="Store or custom domain not found")
    
    store.domain_status = DomainStatus.ACTIVE
    store.domain_verified_at = datetime.utcnow()
    await db.flush()
    
    return {"message": "Custom domain verified"}


# Reserved Slugs
@router.get("/reserved-slugs")
async def list_reserved_slugs(
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List reserved slugs."""
    result = await db.execute(select(ReservedSlug).order_by(ReservedSlug.slug))
    slugs = result.scalars().all()
    return {"slugs": [{"slug": s.slug, "reason": s.reason} for s in slugs]}


@router.post("/reserved-slugs")
async def add_reserved_slug(
    slug: str = Query(..., min_length=1, max_length=100),
    reason: str = Query(""),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Add reserved slug."""
    settings_service = SettingsService(db)
    try:
        reserved = await settings_service.add_reserved_slug(slug.lower(), reason, current_user.user_id)
    except ValueError:
        raise HTTPException(status_code=409, detail="Slug is already reserved")
    return {"slug": reserved.slug, "reason": reserved.reason}


@router.delete("/reserved-slugs/{slug}")
async def remove_reserved_slug(
    slug: str,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Remove reserved slug."""
    settings_service = SettingsService(db)
    success = await settings_service.remove_reserved_slug(slug, current_user.user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Slug not found")
    return {"message": "Reserved slug removed"}


# Platform Settings
@router.get("/settings", response_model=PlatformSettingsResponse)
async def get_platform_settings(
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get platform settings."""
    settings_service = SettingsService(db)
    settings = await settings_service.get_platform_settings()
    return settings


@router.patch("/settings", response_model=PlatformSettingsResponse)
async def update_platform_settings(
    data: PlatformSettingsUpdate,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update platform settings."""
    settings_service = SettingsService(db)
    return await settings_service.update_platform_settings(data, current_user.user_id)


# Audit Logs
@router.get("/audit-logs", response_model=AuditLogListResponse)
async def get_audit_logs(
    pagination: PaginationParams = Depends(get_pagination),
    actor_id: Optional[UUID] = Query(None),
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[UUID] = Query(None),
    action: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get audit logs."""
    audit_service = AuditService(db)
    result = await audit_service.get_logs(
        pagination, actor_id, entity_type, entity_id, action, date_from, date_to
    )
    return AuditLogListResponse(
        logs=result.items,
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        total_pages=result.total_pages,
        has_next=result.has_next,
        has_prev=result.has_prev,
    )


# Maintenance Mode
@router.post("/maintenance")
async def toggle_maintenance_mode(
    enabled: bool = Query(...),
    message: Optional[str] = Query(None),
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Toggle maintenance mode."""
    settings_service = SettingsService(db)
    settings = await settings_service.get_platform_settings()
    
    settings.maintenance_mode = enabled
    if message:
        settings.maintenance_message = message
    settings.updated_at = datetime.utcnow()
    await db.flush()
    
    return {"maintenance_mode": enabled, "message": message}