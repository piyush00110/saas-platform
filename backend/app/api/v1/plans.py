"""Plans API routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_current_super_admin,
    get_pagination,
    get_sort,
)
from app.schemas.plan import PlanCreate, PlanUpdate, PlanResponse, PlanListResponse
from app.schemas.base import PaginationParams, SortParams
from app.services.plan_service import PlanService
from app.models.plan import PlanBillingCycle


router = APIRouter(prefix="/plans", tags=["Plans"])


@router.get("/", response_model=PlanListResponse)
async def list_plans(
    pagination: PaginationParams = Depends(get_pagination),
    sort: SortParams = Depends(get_sort),
    active_only: bool = Query(True),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all plans."""
    plan_service = PlanService(db)
    result = await plan_service.list_plans(pagination, active_only)
    return PlanListResponse(
        plans=result.items,
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        total_pages=result.total_pages,
        has_next=result.has_next,
        has_prev=result.has_prev,
    )


@router.get("/active", response_model=PlanListResponse)
async def list_active_plans(
    db: AsyncSession = Depends(get_db),
):
    """List active plans (public endpoint for pricing page)."""
    plan_service = PlanService(db)
    plans = await plan_service.get_active_plans()
    return PlanListResponse(
        plans=plans,
        total=len(plans),
        page=1,
        per_page=len(plans),
        total_pages=1,
        has_next=False,
        has_prev=False,
    )


@router.get("/{plan_id}", response_model=PlanResponse)
async def get_plan(
    plan_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get plan by ID."""
    plan_service = PlanService(db)
    plan = await plan_service.get_by_id(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan


# Super Admin only routes
@router.post("/", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
async def create_plan(
    data: PlanCreate,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new plan (super admin only)."""
    plan_service = PlanService(db)
    return await plan_service.create(data, current_user.user_id)


@router.patch("/{plan_id}", response_model=PlanResponse)
async def update_plan(
    plan_id: UUID,
    data: PlanUpdate,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update plan (super admin only)."""
    plan_service = PlanService(db)
    return await plan_service.update(plan_id, data, current_user.user_id)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_plan(
    plan_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete plan (super admin only)."""
    plan_service = PlanService(db)
    await plan_service.delete(plan_id, current_user.user_id)


@router.post("/{plan_id}/duplicate", response_model=PlanResponse)
async def duplicate_plan(
    plan_id: UUID,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Duplicate a plan (super admin only)."""
    plan_service = PlanService(db)
    plan = await plan_service.get_by_id(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # Create duplicate with modified slug
    from app.schemas.plan import PlanCreate
    duplicate_data = PlanCreate(
        name=f"{plan.name} (Copy)",
        slug=f"{plan.slug}-copy",
        description=plan.description,
        price_inr=plan.price_inr,
        billing_cycle=plan.billing_cycle,
        max_products=plan.max_products,
        max_storage_mb=plan.max_storage_mb,
        max_orders_per_month=plan.max_orders_per_month,
        max_staff_accounts=plan.max_staff_accounts,
        features_json=plan.features_json,
        is_active=False,  # Start as inactive
        is_popular=False,
        sort_order=plan.sort_order + 1,
        trial_days=plan.trial_days,
    )
    
    return await plan_service.create(duplicate_data, current_user.user_id)