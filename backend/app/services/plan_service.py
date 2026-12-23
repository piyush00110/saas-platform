"""Plan service."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, ConflictError
from app.models.plan import Plan, PlanBillingCycle
from app.schemas.plan import PlanCreate, PlanUpdate
from app.schemas.base import PaginationParams, PaginatedResponse


class PlanService:
    """Plan service for managing subscription plans."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, plan_id: UUID) -> Optional[Plan]:
        """Get plan by ID."""
        result = await self.db.execute(
            select(Plan).where(Plan.id == plan_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_slug(self, slug: str) -> Optional[Plan]:
        """Get plan by slug."""
        result = await self.db.execute(
            select(Plan).where(Plan.slug == slug)
        )
        return result.scalar_one_or_none()
    
    async def create(self, data: PlanCreate, actor_id: Optional[UUID] = None) -> Plan:
        """Create a new plan."""
        # Check if slug exists
        existing = await self.get_by_slug(data.slug)
        if existing:
            raise ConflictError("Plan slug already exists", details={"slug": data.slug})
        
        plan = Plan(**data.model_dump())
        self.db.add(plan)
        await self.db.flush()
        await self.db.refresh(plan)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="plan.created",
            entity_type="plan",
            entity_id=plan.id,
            new_values=data.model_dump(),
        )
        
        return plan
    
    async def update(self, plan_id: UUID, data: PlanUpdate, actor_id: Optional[UUID] = None) -> Plan:
        """Update plan."""
        plan = await self.get_by_id(plan_id)
        if not plan:
            raise NotFoundError("Plan", str(plan_id))
        
        old_values = {
            "name": plan.name,
            "description": plan.description,
            "price_inr": plan.price_inr,
            "billing_cycle": plan.billing_cycle.value,
            "max_products": plan.max_products,
            "max_storage_mb": plan.max_storage_mb,
            "max_orders_per_month": plan.max_orders_per_month,
            "max_staff_accounts": plan.max_staff_accounts,
            "features_json": plan.features_json,
            "is_active": plan.is_active,
            "is_popular": plan.is_popular,
            "sort_order": plan.sort_order,
            "trial_days": plan.trial_days,
        }
        
        update_data = data.model_dump(exclude_unset=True)
        
        # Check slug uniqueness if changed
        if "slug" in update_data:
            existing = await self.get_by_slug(update_data["slug"])
            if existing and existing.id != plan_id:
                raise ConflictError("Plan slug already exists", details={"slug": update_data["slug"]})
        
        for field, value in update_data.items():
            setattr(plan, field, value)
        
        plan.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(plan)
        
        # Log audit
        new_values = {k: getattr(plan, k) for k in old_values.keys()}
        if "billing_cycle" in new_values:
            new_values["billing_cycle"] = new_values["billing_cycle"].value
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="plan.updated",
            entity_type="plan",
            entity_id=plan.id,
            old_values=old_values,
            new_values=new_values,
        )
        
        return plan
    
    async def delete(self, plan_id: UUID, actor_id: Optional[UUID] = None) -> None:
        """Delete plan (soft delete by setting inactive)."""
        plan = await self.get_by_id(plan_id)
        if not plan:
            raise NotFoundError("Plan", str(plan_id))
        
        plan.is_active = False
        plan.updated_at = datetime.utcnow()
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="plan.deleted",
            entity_type="plan",
            entity_id=plan.id,
            old_values={"is_active": True},
            new_values={"is_active": False},
        )
    
    async def list_plans(
        self,
        pagination: PaginationParams,
        active_only: bool = False,
    ) -> "PaginatedResponse[Plan]":
        """List plans with pagination."""
        query = select(Plan)
        
        if active_only:
            query = query.where(Plan.is_active == True)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(Plan.sort_order, Plan.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        plans = result.scalars().all()
        
        return PaginatedResponse.create(plans, total, pagination)
    
    async def get_active_plans(self) -> List[Plan]:
        """Get all active plans sorted by sort_order."""
        result = await self.db.execute(
            select(Plan)
            .where(Plan.is_active == True)
            .order_by(Plan.sort_order, Plan.price_inr)
        )
        return result.scalars().all()