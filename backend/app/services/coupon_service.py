"""Coupon service."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ConflictError, ValidationError
from app.models.coupon import Coupon, CouponUsage
from app.models.order import Order
from app.schemas.payment import CouponCreate, CouponUpdate, CouponValidate, CouponValidateResponse
from app.schemas.base import PaginationParams, PaginatedResponse


class CouponService:
    """Coupon service for managing coupons."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, coupon_id: UUID, store_id: Optional[UUID] = None) -> Optional[Coupon]:
        """Get coupon by ID."""
        query = select(Coupon).where(Coupon.id == coupon_id)
        if store_id is not None:
            query = query.where(
                or_(Coupon.store_id == store_id, Coupon.store_id.is_(None))
            )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_code(self, store_id: UUID, code: str) -> Optional[Coupon]:
        """Get coupon by code (store-specific or platform-wide)."""
        result = await self.db.execute(
            select(Coupon).where(
                Coupon.code == code.upper(),
                or_(Coupon.store_id == store_id, Coupon.store_id.is_(None)),
            )
        )
        return result.scalar_one_or_none()
    
    async def create(self, store_id: Optional[UUID], data: CouponCreate, actor_id: Optional[UUID] = None) -> Coupon:
        """Create a new coupon."""
        # Check code uniqueness
        query = select(Coupon).where(
            Coupon.code == data.code.upper(),
            or_(Coupon.store_id == store_id, Coupon.store_id.is_(None)),
        )
        result = await self.db.execute(query)
        if result.scalar_one_or_none():
            raise ConflictError("Coupon code already exists", details={"code": data.code})
        
        # Validate discount value
        if data.discount_type == "percentage" and data.discount_value > 100:
            raise ValidationError("Percentage discount cannot exceed 100%")
        
        coupon = Coupon(
            store_id=store_id,
            code=data.code.upper(),
            name=data.name,
            description=data.description,
            discount_type=data.discount_type,
            discount_value=data.discount_value,
            min_order_amount=data.min_order_amount,
            max_discount_amount=data.max_discount_amount,
            usage_limit=data.usage_limit,
            per_customer_limit=data.per_customer_limit,
            starts_at=data.starts_at or datetime.utcnow(),
            expires_at=data.expires_at,
            is_active=data.is_active,
            applicable_products=[str(pid) for pid in data.applicable_products],
            applicable_categories=[str(cid) for cid in data.applicable_categories],
        )
        
        self.db.add(coupon)
        await self.db.flush()
        await self.db.refresh(coupon)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="coupon.created",
            entity_type="coupon",
            entity_id=coupon.id,
            new_values=data.model_dump(),
        )
        
        return coupon
    
    async def update(self, coupon_id: UUID, store_id: UUID, data: CouponUpdate, actor_id: Optional[UUID] = None) -> Coupon:
        """Update coupon."""
        coupon = await self.get_by_id(coupon_id, store_id)
        if not coupon:
            raise NotFoundError("Coupon", str(coupon_id))
        
        old_values = {
            "name": coupon.name,
            "description": coupon.description,
            "discount_type": coupon.discount_type,
            "discount_value": coupon.discount_value,
            "min_order_amount": coupon.min_order_amount,
            "max_discount_amount": coupon.max_discount_amount,
            "usage_limit": coupon.usage_limit,
            "per_customer_limit": coupon.per_customer_limit,
            "expires_at": coupon.expires_at.isoformat() if coupon.expires_at else None,
            "is_active": coupon.is_active,
            "applicable_products": coupon.applicable_products,
            "applicable_categories": coupon.applicable_categories,
        }
        
        update_data = data.model_dump(exclude_unset=True)
        if "applicable_products" in update_data and update_data["applicable_products"] is not None:
            update_data["applicable_products"] = [str(pid) for pid in update_data["applicable_products"]]
        if "applicable_categories" in update_data and update_data["applicable_categories"] is not None:
            update_data["applicable_categories"] = [str(cid) for cid in update_data["applicable_categories"]]
        
        # Validate discount value
        if "discount_type" in update_data or "discount_value" in update_data:
            discount_type = update_data.get("discount_type", coupon.discount_type)
            discount_value = update_data.get("discount_value", coupon.discount_value)
            if discount_type == "percentage" and discount_value > 100:
                raise ValidationError("Percentage discount cannot exceed 100%")
        
        for field, value in update_data.items():
            setattr(coupon, field, value)
        
        coupon.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(coupon)
        
        # Log audit
        new_values = {k: getattr(coupon, k) for k in old_values.keys()}
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="coupon.updated",
            entity_type="coupon",
            entity_id=coupon.id,
            old_values=old_values,
            new_values=new_values,
        )
        
        return coupon
    
    async def delete(self, coupon_id: UUID, store_id: UUID, actor_id: Optional[UUID] = None) -> None:
        """Delete coupon."""
        coupon = await self.get_by_id(coupon_id, store_id)
        if not coupon:
            raise NotFoundError("Coupon", str(coupon_id))
        
        await self.db.delete(coupon)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="coupon.deleted",
            entity_type="coupon",
            entity_id=coupon.id,
            old_values={"code": coupon.code, "name": coupon.name},
        )
    
    async def validate(self, store_id: UUID, data: CouponValidate) -> CouponValidateResponse:
        """Validate coupon for cart."""
        coupon = await self.get_by_code(store_id, data.code)
        
        if not coupon:
            return CouponValidateResponse(valid=False, error="Invalid coupon code")
        
        # Check active
        if not coupon.is_active:
            return CouponValidateResponse(valid=False, error="Coupon is not active")
        
        # Check date range
        now = datetime.utcnow()
        if coupon.starts_at and coupon.starts_at > now:
            return CouponValidateResponse(valid=False, error="Coupon not yet valid")
        if coupon.expires_at and coupon.expires_at < now:
            return CouponValidateResponse(valid=False, error="Coupon has expired")
        
        # Check usage limit
        if coupon.usage_limit and coupon.usage_count >= coupon.usage_limit:
            return CouponValidateResponse(valid=False, error="Coupon usage limit reached")
        
        # Check minimum order amount
        if data.cart_total < coupon.min_order_amount:
            return CouponValidateResponse(
                valid=False,
                error=f"Minimum order amount of ₹{coupon.min_order_amount/100:.2f} required"
            )
        
        # Check applicable products/categories
        if coupon.applicable_products:
            cart_ids = {str(pid) for pid in data.product_ids}
            product_match = any(str(pid) in cart_ids for pid in coupon.applicable_products)
            if not product_match:
                return CouponValidateResponse(valid=False, error="Coupon not applicable to cart items")
        
        if coupon.applicable_categories:
            # Would need to check product categories
            pass
        
        # Calculate discount
        discount_amount = 0
        if coupon.discount_type == "percentage":
            discount_amount = int(data.cart_total * coupon.discount_value / 100)
        else:
            discount_amount = coupon.discount_value
        
        # Apply max discount cap
        if coupon.max_discount_amount and discount_amount > coupon.max_discount_amount:
            discount_amount = coupon.max_discount_amount
        
        return CouponValidateResponse(
            valid=True,
            coupon=coupon,
            discount_amount=discount_amount,
        )
    
    async def apply_coupon(
        self,
        coupon_id: UUID,
        order_id: UUID,
        customer_email: str,
        discount_amount: int,
        actor_id: Optional[UUID] = None,
    ) -> CouponUsage:
        """Apply coupon to order."""
        coupon = await self.get_by_id(coupon_id)
        if not coupon:
            raise NotFoundError("Coupon", str(coupon_id))
        
        # Check per-customer limit
        if coupon.per_customer_limit > 0:
            usage_count = await self.db.scalar(
                select(func.count(CouponUsage.id)).where(
                    CouponUsage.coupon_id == coupon_id,
                    CouponUsage.customer_email == customer_email,
                )
            )
            if usage_count >= coupon.per_customer_limit:
                raise ValidationError("Customer has reached usage limit for this coupon")
        
        # Create usage record
        usage = CouponUsage(
            coupon_id=coupon_id,
            order_id=order_id,
            customer_email=customer_email,
            discount_amount=discount_amount,
        )
        
        self.db.add(usage)
        
        # Increment usage count
        coupon.usage_count += 1
        coupon.updated_at = datetime.utcnow()
        
        await self.db.flush()
        await self.db.refresh(usage)
        
        return usage
    
    async def list_coupons(
        self,
        store_id: UUID,
        pagination: PaginationParams,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> "PaginatedResponse[Coupon]":
        """List coupons for store."""
        query = select(Coupon).where(
            or_(Coupon.store_id == store_id, Coupon.store_id.is_(None))
        )
        
        if is_active is not None:
            query = query.where(Coupon.is_active == is_active)
        if search:
            search_term = f"%{search}%"
            query = query.where(
                Coupon.code.ilike(search_term) | Coupon.name.ilike(search_term)
            )
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(Coupon.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        coupons = result.scalars().all()
        
        return PaginatedResponse.create(coupons, total, pagination)