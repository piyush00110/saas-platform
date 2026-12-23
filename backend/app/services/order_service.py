"""Order service."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, ValidationError
from app.models.order import Order, OrderStatusHistory, OrderStatus, PaymentStatus, PaymentMode
from app.models.product import Product
from app.models.store import Store
from app.schemas.order import OrderCreate, OrderUpdate, OrderStatusUpdate, OrderItem
from app.schemas.base import PaginationParams, PaginatedResponse


class OrderService:
    """Order service for managing orders."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, order_id: UUID, store_id: Optional[UUID] = None) -> Optional[Order]:
        """Get order by ID."""
        query = select(Order).where(Order.id == order_id)
        if store_id:
            query = query.where(Order.store_id == store_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_order_number(self, store_id: UUID, order_number: str) -> Optional[Order]:
        """Get order by order number."""
        result = await self.db.execute(
            select(Order).where(
                Order.store_id == store_id,
                Order.order_number == order_number,
            )
        )
        return result.scalar_one_or_none()
    
    async def create(self, store_id: UUID, data: OrderCreate, actor_id: Optional[UUID] = None) -> Order:
        """Create a new order."""
        # Verify store exists
        from app.services.store_service import StoreService
        store_service = StoreService(self.db)
        store = await store_service.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        # Generate order number
        prefix = store.name[:3].upper().replace(" ", "")
        import random
        order_number = f"{prefix}-{datetime.utcnow().strftime('%y%m%d')}-{random.randint(10000, 99999)}"
        
        # Validate products and calculate totals
        items = []
        subtotal = 0
        
        for item_data in data.items:
            product = await self.db.get(Product, item_data.product_id)
            if not product or product.store_id != store_id:
                raise NotFoundError("Product", str(item_data.product_id))
            
            if not product.is_active:
                raise ValidationError(f"Product {product.name} is not available")
            
            if product.track_inventory and product.quantity < item_data.quantity:
                if not product.allow_backorder:
                    raise ValidationError(f"Insufficient inventory for {product.name}")
            
            item_total = product.price * item_data.quantity
            subtotal += item_total
            
            items.append({
                "product_id": str(product.id),
                "product_name": product.name,
                "product_slug": product.slug,
                "variant_name": item_data.variant_name,
                "variant_attributes": item_data.variant_attributes,
                "quantity": item_data.quantity,
                "price": product.price,
                "total": item_total,
                "image_url": product.images_json[0] if product.images_json else None,
            })
        
        total_amount = subtotal - data.discount_amount + data.shipping_amount + data.tax_amount
        
        order = Order(
            store_id=store_id,
            order_number=order_number,
            customer_email=data.customer_email,
            customer_name=data.customer_name,
            customer_phone=data.customer_phone,
            billing_address=data.billing_address.model_dump(),
            shipping_address=data.shipping_address.model_dump(),
            items_json=items,
            subtotal=subtotal,
            discount_amount=data.discount_amount,
            shipping_amount=data.shipping_amount,
            tax_amount=data.tax_amount,
            total_amount=total_amount,
            currency=data.currency,
            payment_mode=data.payment_mode,
            coupon_code=data.coupon_code,
            coupon_discount=data.coupon_discount,
            customer_note=data.customer_note,
            order_status=OrderStatus.PENDING,
            payment_status=PaymentStatus.PENDING if data.payment_mode != PaymentMode.COD else PaymentStatus.PENDING,
        )
        
        self.db.add(order)
        await self.db.flush()
        
        # Create initial status history
        history = OrderStatusHistory(
            order_id=order.id,
            from_status=None,
            to_status=OrderStatus.PENDING,
            changed_by=actor_id,
            note="Order created",
        )
        self.db.add(history)
        
        # Update inventory
        for item_data in data.items:
            product = await self.db.get(Product, item_data.product_id)
            if product and product.track_inventory:
                product.quantity -= item_data.quantity
        
        # Update store analytics
        store.total_orders += 1
        store.total_revenue += total_amount
        
        await self.db.flush()
        await self.db.refresh(order)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="order.created",
            entity_type="order",
            entity_id=order.id,
            new_values={"order_number": order.order_number, "total_amount": total_amount},
        )
        
        return order
    
    async def update(self, order_id: UUID, store_id: UUID, data: OrderUpdate, actor_id: Optional[UUID] = None) -> Order:
        """Update order."""
        order = await self.get_by_id(order_id, store_id)
        if not order:
            raise NotFoundError("Order", str(order_id))
        
        old_values = {
            "order_status": order.order_status.value,
            "payment_status": order.payment_status.value,
            "tracking_number": order.tracking_number,
            "tracking_url": order.tracking_url,
            "internal_note": order.internal_note,
        }
        
        update_data = data.model_dump(exclude_unset=True)
        
        # Handle status changes
        if "order_status" in update_data:
            new_status = update_data["order_status"]
            if new_status != order.order_status:
                # Create status history
                history = OrderStatusHistory(
                    order_id=order.id,
                    from_status=order.order_status,
                    to_status=new_status,
                    changed_by=actor_id,
                    note=update_data.get("note"),
                )
                self.db.add(history)
                
                # Set timestamps
                if new_status == OrderStatus.SHIPPED:
                    order.shipped_at = datetime.utcnow()
                elif new_status == OrderStatus.DELIVERED:
                    order.delivered_at = datetime.utcnow()
                elif new_status == OrderStatus.CANCELLED:
                    order.cancelled_at = datetime.utcnow()
                    order.cancellation_reason = update_data.get("note", "Cancelled by admin")
        
        for field, value in update_data.items():
            if field not in ["note"]:
                setattr(order, field, value)
        
        order.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(order)
        
        # Log audit
        new_values = {k: getattr(order, k) for k in old_values.keys()}
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="order.updated",
            entity_type="order",
            entity_id=order.id,
            old_values=old_values,
            new_values=new_values,
        )
        
        return order
    
    async def update_status(self, order_id: UUID, store_id: UUID, data: OrderStatusUpdate, actor_id: Optional[UUID] = None) -> Order:
        """Update order status."""
        return await self.update(order_id, store_id, OrderUpdate(**data.model_dump()), actor_id)
    
    async def cancel(self, order_id: UUID, store_id: UUID, reason: str, actor_id: Optional[UUID] = None) -> Order:
        """Cancel order and restore inventory."""
        order = await self.get_by_id(order_id, store_id)
        if not order:
            raise NotFoundError("Order", str(order_id))
        
        if order.order_status in [OrderStatus.DELIVERED, OrderStatus.CANCELLED, OrderStatus.REFUNDED]:
            raise ValidationError(f"Cannot cancel order in {order.order_status.value} status")
        
        # Restore inventory
        for item in order.items_json:
            product = await self.db.get(Product, UUID(item["product_id"]))
            if product and product.track_inventory:
                product.quantity += item["quantity"]
        
        previous_status = order.order_status
        
        # Update order
        order.order_status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.utcnow()
        order.cancellation_reason = reason
        order.updated_at = datetime.utcnow()
        
        # Create status history
        history = OrderStatusHistory(
            order_id=order.id,
            from_status=previous_status,
            to_status=OrderStatus.CANCELLED,
            changed_by=actor_id,
            note=reason,
        )
        self.db.add(history)
        
        await self.db.flush()
        await self.db.refresh(order)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="order.cancelled",
            entity_type="order",
            entity_id=order.id,
            new_values={"reason": reason},
        )
        
        return order
    
    async def list_orders(
        self,
        store_id: UUID,
        pagination: PaginationParams,
        order_status: Optional[OrderStatus] = None,
        payment_status: Optional[PaymentStatus] = None,
        customer_email: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> "PaginatedResponse[Order]":
        """List orders with filters."""
        query = select(Order).where(Order.store_id == store_id)
        
        if order_status:
            query = query.where(Order.order_status == order_status)
        if payment_status:
            query = query.where(Order.payment_status == payment_status)
        if customer_email:
            query = query.where(Order.customer_email.ilike(f"%{customer_email}%"))
        if date_from:
            query = query.where(Order.created_at >= date_from)
        if date_to:
            query = query.where(Order.created_at <= date_to)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(Order.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        orders = result.scalars().all()
        
        return PaginatedResponse.create(orders, total, pagination)
    
    async def get_order_stats(self, store_id: UUID, date_from: Optional[datetime] = None, date_to: Optional[datetime] = None) -> dict:
        """Get order statistics for store."""
        query = select(
            func.count(Order.id).label("total_orders"),
            func.sum(Order.total_amount).label("total_revenue"),
            func.avg(Order.total_amount).label("avg_order_value"),
        ).where(Order.store_id == store_id)
        
        if date_from:
            query = query.where(Order.created_at >= date_from)
        if date_to:
            query = query.where(Order.created_at <= date_to)
        
        result = await self.db.execute(query)
        row = result.one()
        
        return {
            "total_orders": row.total_orders or 0,
            "total_revenue": row.total_revenue or 0,
            "avg_order_value": int(row.avg_order_value) if row.avg_order_value else 0,
        }