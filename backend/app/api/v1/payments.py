"""Payments API routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_current_store_admin,
    get_store_context,
    get_current_super_admin,
)
from app.schemas.payment import (
    PaymentIntentCreate,
    PaymentIntentResponse,
    RazorpayOrderCreate,
    RazorpayOrderResponse,
    RazorpayWebhookPayload,
    SubscriptionCreate,
    SubscriptionResponse,
    CouponCreate,
    CouponUpdate,
    CouponResponse,
    CouponValidate,
    CouponValidateResponse,
    CouponListResponse,
)
from app.services.payment_service import PaymentService, RazorpayService
from app.services.subscription_service import SubscriptionService
from app.services.coupon_service import CouponService
from app.models.subscription import SubscriptionStatus


router = APIRouter(prefix="/payments", tags=["Payments"])


# Razorpay order creation for checkout
@router.post("/razorpay/order", response_model=RazorpayOrderResponse)
async def create_razorpay_order(
    data: RazorpayOrderCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create Razorpay order for payment."""
    razorpay = RazorpayService()
    order = razorpay.create_order(data)
    return order


# Payment intent (for subscriptions, etc.)
@router.post("/intent", response_model=PaymentIntentResponse)
async def create_payment_intent(
    data: PaymentIntentCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create payment intent."""
    payment_service = PaymentService(db)
    payment = await payment_service.create_payment_intent(data, current_user.user_id)
    return payment


# Subscription management
@router.post("/subscribe", response_model=SubscriptionResponse)
async def create_subscription(
    data: SubscriptionCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create subscription (after payment)."""
    subscription_service = SubscriptionService(db)
    
    # Get plan
    from app.services.plan_service import PlanService
    plan_service = PlanService(db)
    plan = await plan_service.get_by_id(data.plan_id)
    if not plan or not plan.is_active:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # Create subscription (will be activated after payment)
    subscription = await subscription_service.create(
        user_id=current_user.user_id,
        plan_id=data.plan_id,
        trial_days=data.trial_days,
        actor_id=current_user.user_id,
    )
    
    return subscription


@router.get("/subscription/me", response_model=SubscriptionResponse)
async def get_my_subscription(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user's active subscription."""
    subscription_service = SubscriptionService(db)
    subscription = await subscription_service.get_active_by_user(current_user.user_id)
    if not subscription:
        raise HTTPException(status_code=404, detail="No active subscription")
    return subscription


@router.post("/subscription/me/cancel")
async def cancel_my_subscription(
    at_period_end: bool = Query(True),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Cancel current user's subscription."""
    subscription_service = SubscriptionService(db)
    subscription = await subscription_service.get_active_by_user(current_user.user_id)
    if not subscription:
        raise HTTPException(status_code=404, detail="No active subscription")
    
    await subscription_service.cancel(subscription.id, at_period_end, current_user.user_id)
    return {"message": "Subscription cancelled"}


# Coupon management (store admin)
@router.post("/coupons", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
async def create_coupon(
    data: CouponCreate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create coupon for store."""
    coupon_service = CouponService(db)
    return await coupon_service.create(store_id, data, current_user.user_id)


@router.get("/coupons", response_model=CouponListResponse)
async def list_coupons(
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """List coupons for store."""
    coupon_service = CouponService(db)
    from app.schemas.base import PaginationParams
    result = await coupon_service.list_coupons(store_id, PaginationParams())
    return CouponListResponse(
        coupons=result.items,
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        total_pages=result.total_pages,
        has_next=result.has_next,
        has_prev=result.has_prev,
    )


@router.get("/coupons/{coupon_id}", response_model=CouponResponse)
async def get_coupon(
    coupon_id: UUID,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get coupon by ID."""
    coupon_service = CouponService(db)
    coupon = await coupon_service.get_by_id(coupon_id, store_id)
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
    return coupon


@router.patch("/coupons/{coupon_id}", response_model=CouponResponse)
async def update_coupon(
    coupon_id: UUID,
    data: CouponUpdate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update coupon."""
    coupon_service = CouponService(db)
    return await coupon_service.update(coupon_id, store_id, data, current_user.user_id)


@router.delete("/coupons/{coupon_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_coupon(
    coupon_id: UUID,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete coupon."""
    coupon_service = CouponService(db)
    await coupon_service.delete(coupon_id, store_id, current_user.user_id)


@router.post("/coupons/validate", response_model=CouponValidateResponse)
async def validate_coupon(
    data: CouponValidate,
    store_id: UUID = Depends(get_store_context),
    db: AsyncSession = Depends(get_db),
):
    """Validate coupon for cart."""
    coupon_service = CouponService(db)
    return await coupon_service.validate(store_id, data)


# Super Admin coupon management (platform-wide)
@router.post("/admin/coupons", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
async def create_platform_coupon(
    data: CouponCreate,
    current_user = Depends(get_current_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create platform-wide coupon (super admin only)."""
    coupon_service = CouponService(db)
    return await coupon_service.create(None, data, current_user.user_id)