"""Orders API routes."""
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
from app.schemas.order import (
    OrderCreate,
    OrderUpdate,
    OrderStatusUpdate,
    OrderResponse,
    OrderListResponse,
)
from app.schemas.base import PaginationParams, SortParams, PaginatedResponse
from app.services.order_service import OrderService
from app.models.order import OrderStatus, PaymentStatus


router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("/", response_model=PaginatedResponse[OrderResponse])
async def list_orders(
    pagination: PaginationParams = Depends(get_pagination),
    sort: SortParams = Depends(get_sort),
    order_status: Optional[OrderStatus] = Query(None),
    payment_status: Optional[PaymentStatus] = Query(None),
    customer_email: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List orders for store."""
    from datetime import datetime
    
    order_service = OrderService(db)
    
    # Parse dates
    dt_from = datetime.fromisoformat(date_from) if date_from else None
    dt_to = datetime.fromisoformat(date_to) if date_to else None
    
    return await order_service.list_orders(
        store_id, pagination, order_status, payment_status, customer_email, dt_from, dt_to
    )


@router.get("/stats")
async def get_order_stats(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get order statistics."""
    from datetime import datetime
    
    order_service = OrderService(db)
    
    dt_from = datetime.fromisoformat(date_from) if date_from else None
    dt_to = datetime.fromisoformat(date_to) if date_to else None
    
    return await order_service.get_order_stats(store_id, dt_from, dt_to)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get order by ID."""
    order_service = OrderService(db)
    order = await order_service.get_by_id(order_id, store_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.get("/number/{order_number}", response_model=OrderResponse)
async def get_order_by_number(
    order_number: str,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get order by order number."""
    order_service = OrderService(db)
    order = await order_service.get_by_order_number(store_id, order_number)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: OrderCreate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new order (storefront checkout)."""
    order_service = OrderService(db)
    return await order_service.create(store_id, data, current_user.user_id)


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: UUID,
    data: OrderUpdate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update order."""
    order_service = OrderService(db)
    return await order_service.update(order_id, store_id, data, current_user.user_id)


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: UUID,
    data: OrderStatusUpdate,
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update order status."""
    order_service = OrderService(db)
    return await order_service.update_status(order_id, store_id, data, current_user.user_id)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: UUID,
    reason: str = Query(..., min_length=1),
    store_id: UUID = Depends(get_store_context),
    current_user = Depends(get_current_store_admin),
    db: AsyncSession = Depends(get_db),
):
    """Cancel order and restore inventory."""
    order_service = OrderService(db)
    return await order_service.cancel(order_id, store_id, reason, current_user.user_id)