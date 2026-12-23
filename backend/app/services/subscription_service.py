"""Subscription service."""
from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, ConflictError, ValidationError, SubscriptionError
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.plan import Plan
from app.models.user import User
from app.schemas.payment import SubscriptionCreate, SubscriptionResponse
from app.schemas.base import PaginationParams, PaginatedResponse


class SubscriptionService:
    """Subscription service for managing user subscriptions."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, subscription_id: UUID) -> Optional[Subscription]:
        """Get subscription by ID."""
        result = await self.db.execute(
            select(Subscription)
            .options(selectinload(Subscription.plan))
            .where(Subscription.id == subscription_id)
        )
        return result.scalar_one_or_none()
    
    async def get_active_by_user(self, user_id: UUID) -> Optional[Subscription]:
        """Get active subscription for user."""
        result = await self.db.execute(
            select(Subscription)
            .options(selectinload(Subscription.plan))
            .where(
                and_(
                    Subscription.user_id == user_id,
                    Subscription.status.in_([SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]),
                )
            )
            .order_by(Subscription.created_at.desc())
            .limit(1)
        )
        return result.scalars().first()
    
    async def create(
        self,
        user_id: UUID,
        plan_id: UUID,
        trial_days: Optional[int] = None,
        actor_id: Optional[UUID] = None,
    ) -> Subscription:
        """Create a new subscription."""
        # Check user exists
        from app.services.user_service import UserService
        user_service = UserService(self.db)
        user = await user_service.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        
        # Check if user already has active subscription
        existing = await self.get_active_by_user(user_id)
        if existing:
            raise ConflictError("User already has an active subscription")
        
        # Get plan
        from app.services.plan_service import PlanService
        plan_service = PlanService(self.db)
        plan = await plan_service.get_by_id(plan_id)
        if not plan or not plan.is_active:
            raise NotFoundError("Plan", str(plan_id))
        
        # Calculate dates
        now = datetime.utcnow()
        trial_days = trial_days or plan.trial_days
        trial_end = now + timedelta(days=trial_days) if trial_days > 0 else None
        
        if plan.billing_cycle.value == "monthly":
            period_end = now + timedelta(days=30)
        else:
            period_end = now + timedelta(days=365)
        
        subscription = Subscription(
            user_id=user_id,
            plan_id=plan_id,
            status=SubscriptionStatus.TRIALING if trial_days > 0 else SubscriptionStatus.ACTIVE,
            current_period_start=now,
            current_period_end=period_end,
            trial_end=trial_end,
        )
        
        self.db.add(subscription)
        await self.db.flush()
        await self.db.refresh(subscription)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id or user_id,
            action="subscription.created",
            entity_type="subscription",
            entity_id=subscription.id,
            new_values={
                "user_id": str(user_id),
                "plan_id": str(plan_id),
                "status": subscription.status.value,
            },
        )
        
        return subscription
    
    async def activate(self, subscription_id: UUID, actor_id: Optional[UUID] = None) -> Subscription:
        """Activate a subscription (after payment)."""
        subscription = await self.get_by_id(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription", str(subscription_id))
        
        if subscription.status not in [SubscriptionStatus.TRIALING, SubscriptionStatus.PAST_DUE]:
            raise SubscriptionError("Subscription cannot be activated")
        
        old_status = subscription.status
        subscription.status = SubscriptionStatus.ACTIVE
        subscription.updated_at = datetime.utcnow()
        
        # Update user role to store_admin if they own a store
        from app.services.user_service import UserService
        from app.models.user import UserRole
        user_service = UserService(self.db)
        user = await user_service.get_by_id(subscription.user_id)
        if user and user.role == UserRole.CUSTOMER:
            user.role = UserRole.STORE_ADMIN
        
        await self.db.flush()
        await self.db.refresh(subscription)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="subscription.activated",
            entity_type="subscription",
            entity_id=subscription.id,
            old_values={"status": old_status.value},
            new_values={"status": subscription.status.value},
        )
        
        return subscription
    
    async def cancel(
        self,
        subscription_id: UUID,
        at_period_end: bool = True,
        actor_id: Optional[UUID] = None,
    ) -> Subscription:
        """Cancel a subscription."""
        subscription = await self.get_by_id(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription", str(subscription_id))
        
        if subscription.status in [SubscriptionStatus.CANCELLED, SubscriptionStatus.EXPIRED]:
            raise SubscriptionError("Subscription already cancelled or expired")
        
        old_status = subscription.status
        subscription.cancel_at_period_end = at_period_end
        subscription.cancelled_at = datetime.utcnow()
        
        if not at_period_end:
            subscription.status = SubscriptionStatus.CANCELLED
        
        subscription.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(subscription)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="subscription.cancelled",
            entity_type="subscription",
            entity_id=subscription.id,
            old_values={"status": old_status.value, "cancel_at_period_end": not at_period_end},
            new_values={"status": subscription.status.value, "cancel_at_period_end": at_period_end},
        )
        
        return subscription
    
    async def renew(self, subscription_id: UUID, actor_id: Optional[UUID] = None) -> Subscription:
        """Renew a subscription for another period."""
        subscription = await self.get_by_id(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription", str(subscription_id))
        
        # Get plan for billing cycle
        from app.services.plan_service import PlanService
        plan_service = PlanService(self.db)
        plan = await plan_service.get_by_id(subscription.plan_id)
        if not plan:
            raise NotFoundError("Plan", str(subscription.plan_id))
        
        old_end = subscription.current_period_end
        now = datetime.utcnow()
        
        if plan.billing_cycle.value == "monthly":
            subscription.current_period_end = subscription.current_period_end + timedelta(days=30)
        else:
            subscription.current_period_end = subscription.current_period_end + timedelta(days=365)
        
        subscription.current_period_start = old_end
        subscription.status = SubscriptionStatus.ACTIVE
        subscription.cancel_at_period_end = False
        subscription.cancelled_at = None
        subscription.updated_at = now
        
        await self.db.flush()
        await self.db.refresh(subscription)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="subscription.renewed",
            entity_type="subscription",
            entity_id=subscription.id,
            old_values={"current_period_end": old_end.isoformat()},
            new_values={"current_period_end": subscription.current_period_end.isoformat()},
        )
        
        return subscription
    
    async def update_usage(
        self,
        subscription_id: UUID,
        products_used: Optional[int] = None,
        storage_used_mb: Optional[int] = None,
        orders_this_month: Optional[int] = None,
        staff_count: Optional[int] = None,
    ) -> Subscription:
        """Update subscription usage metrics."""
        subscription = await self.get_by_id(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription", str(subscription_id))
        
        if products_used is not None:
            subscription.products_used = products_used
        if storage_used_mb is not None:
            subscription.storage_used_mb = storage_used_mb
        if orders_this_month is not None:
            subscription.orders_this_month = orders_this_month
        if staff_count is not None:
            subscription.staff_count = staff_count
        
        subscription.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(subscription)
        
        return subscription
    
    async def check_limits(self, subscription_id: UUID) -> dict:
        """Check if subscription limits are exceeded."""
        subscription = await self.get_by_id(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription", str(subscription_id))
        
        plan = subscription.plan
        
        return {
            "products": {
                "used": subscription.products_used,
                "limit": plan.max_products,
                "exceeded": subscription.products_used >= plan.max_products,
            },
            "storage_mb": {
                "used": subscription.storage_used_mb,
                "limit": plan.max_storage_mb,
                "exceeded": subscription.storage_used_mb >= plan.max_storage_mb,
            },
            "orders_this_month": {
                "used": subscription.orders_this_month,
                "limit": plan.max_orders_per_month,
                "exceeded": subscription.orders_this_month >= plan.max_orders_per_month,
            },
            "staff": {
                "used": subscription.staff_count,
                "limit": plan.max_staff_accounts,
                "exceeded": subscription.staff_count >= plan.max_staff_accounts,
            },
        }
    
    async def list_subscriptions(
        self,
        pagination: PaginationParams,
        user_id: Optional[UUID] = None,
        status: Optional[SubscriptionStatus] = None,
    ) -> "PaginatedResponse[Subscription]":
        """List subscriptions with filters."""
        query = select(Subscription).options(selectinload(Subscription.plan))
        
        if user_id:
            query = query.where(Subscription.user_id == user_id)
        if status:
            query = query.where(Subscription.status == status)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(Subscription.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        subscriptions = result.scalars().all()
        
        return PaginatedResponse.create(subscriptions, total, pagination)