"""Analytics service."""
from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import StoreAnalyticsDaily, PlatformAnalyticsDaily
from app.models.order import Order, OrderStatus, PaymentStatus
from app.models.store import Store
from app.models.user import User
from app.models.subscription import Subscription, SubscriptionStatus


class AnalyticsService:
    """Analytics service for tracking metrics."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # Store Analytics
    
    async def get_store_analytics(
        self,
        store_id: UUID,
        days: int = 30,
    ) -> List[StoreAnalyticsDaily]:
        """Get store analytics for last N days."""
        start_date = date.today() - timedelta(days=days)
        result = await self.db.execute(
            select(StoreAnalyticsDaily)
            .where(
                StoreAnalyticsDaily.store_id == store_id,
                StoreAnalyticsDaily.date >= start_date,
            )
            .order_by(StoreAnalyticsDaily.date)
        )
        return result.scalars().all()
    
    async def get_store_summary(
        self,
        store_id: UUID,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Get store analytics summary."""
        start_date = date.today() - timedelta(days=days)
        
        # Get daily analytics
        analytics = await self.get_store_analytics(store_id, days)
        
        total_visitors = sum(a.visitors for a in analytics)
        total_sessions = sum(a.sessions for a in analytics)
        total_pageviews = sum(a.pageviews for a in analytics)
        total_orders = sum(a.orders_count for a in analytics)
        total_revenue = sum(a.revenue for a in analytics)
        
        avg_conversion = (
            sum(a.conversion_rate for a in analytics if a.conversion_rate) / len(analytics)
            if analytics else 0
        )
        
        return {
            "period_days": days,
            "total_visitors": total_visitors,
            "total_sessions": total_sessions,
            "total_pageviews": total_pageviews,
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "avg_conversion_rate": round(avg_conversion, 4),
            "daily_data": [
                {
                    "date": a.date.isoformat(),
                    "visitors": a.visitors,
                    "sessions": a.sessions,
                    "pageviews": a.pageviews,
                    "orders": a.orders_count,
                    "revenue": a.revenue,
                    "conversion_rate": a.conversion_rate,
                }
                for a in analytics
            ],
        }
    
    async def record_store_visit(
        self,
        store_id: UUID,
        is_new_session: bool = True,
    ) -> None:
        """Record a store visit (called from storefront)."""
        today = date.today()
        
        # Upsert analytics
        from sqlalchemy.dialects.postgresql import insert
        stmt = insert(StoreAnalyticsDaily).values(
            store_id=store_id,
            date=today,
            visitors=1,
            sessions=1 if is_new_session else 0,
            pageviews=1,
        ).on_conflict_do_update(
            index_elements=["store_id", "date"],
            set_={
                "visitors": StoreAnalyticsDaily.visitors + 1,
                "sessions": StoreAnalyticsDaily.sessions + (1 if is_new_session else 0),
                "pageviews": StoreAnalyticsDaily.pageviews + 1,
                "updated_at": datetime.utcnow(),
            },
        )
        await self.db.execute(stmt)
        await self.db.flush()
    
    async def record_pageview(self, store_id: UUID) -> None:
        """Record a pageview."""
        today = date.today()
        
        from sqlalchemy.dialects.postgresql import insert
        stmt = insert(StoreAnalyticsDaily).values(
            store_id=store_id,
            date=today,
            pageviews=1,
        ).on_conflict_do_update(
            index_elements=["store_id", "date"],
            set_={
                "pageviews": StoreAnalyticsDaily.pageviews + 1,
                "updated_at": datetime.utcnow(),
            },
        )
        await self.db.execute(stmt)
        await self.db.flush()
    
    async def record_order(self, store_id: UUID, order_total: int) -> None:
        """Record an order (called from order service)."""
        today = date.today()
        
        from sqlalchemy.dialects.postgresql import insert
        stmt = insert(StoreAnalyticsDaily).values(
            store_id=store_id,
            date=today,
            orders_count=1,
            revenue=order_total,
        ).on_conflict_do_update(
            index_elements=["store_id", "date"],
            set_={
                "orders_count": StoreAnalyticsDaily.orders_count + 1,
                "revenue": StoreAnalyticsDaily.revenue + order_total,
                "updated_at": datetime.utcnow(),
            },
        )
        await self.db.execute(stmt)
        await self.db.flush()
    
    # Platform Analytics (Super Admin)
    
    async def get_platform_analytics(
        self,
        days: int = 30,
    ) -> List[PlatformAnalyticsDaily]:
        """Get platform analytics for last N days."""
        start_date = date.today() - timedelta(days=days)
        result = await self.db.execute(
            select(PlatformAnalyticsDaily)
            .where(PlatformAnalyticsDaily.date >= start_date)
            .order_by(PlatformAnalyticsDaily.date)
        )
        return result.scalars().all()
    
    async def get_platform_summary(self, days: int = 30) -> Dict[str, Any]:
        """Get platform analytics summary."""
        start_date = date.today() - timedelta(days=days)
        
        # Current totals
        total_users = await self.db.scalar(select(func.count(User.id))) or 0
        active_stores = await self.db.scalar(
            select(func.count(Store.id)).where(Store.is_live == True)
        ) or 0
        
        # Active subscriptions
        active_subs = await self.db.scalar(
            select(func.count(Subscription.id)).where(
                Subscription.status.in_([SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING])
            )
        ) or 0
        
        # Revenue calculations
        from app.models.payment import PlatformPayment, PaymentStatus
        revenue_result = await self.db.execute(
            select(func.sum(PlatformPayment.amount)).where(
                PlatformPayment.status == PaymentStatus.PAID,
            )
        )
        total_revenue = revenue_result.scalar() or 0
        
        # MRR calculation (monthly recurring revenue from active subscriptions)
        mrr_result = await self.db.execute(
            select(func.sum(Plan.price_inr)).select_from(
                Subscription.__table__.join(Plan, Subscription.plan_id == Plan.id)
            ).where(
                Subscription.status == SubscriptionStatus.ACTIVE,
            )
        )
        mrr = mrr_result.scalar() or 0
        
        # Orders today
        today = date.today()
        orders_today = await self.db.scalar(
            select(func.count(Order.id)).where(
                func.date(Order.created_at) == today,
            )
        ) or 0
        
        # New users today
        new_users_today = await self.db.scalar(
            select(func.count(User.id)).where(
                func.date(User.created_at) == today,
            )
        ) or 0
        
        # New stores today
        new_stores_today = await self.db.scalar(
            select(func.count(Store.id)).where(
                func.date(Store.created_at) == today,
            )
        ) or 0
        
        return {
            "total_users": total_users,
            "active_stores": active_stores,
            "active_subscriptions": active_subs,
            "total_revenue": total_revenue,
            "mrr": mrr,
            "arr": mrr * 12,
            "orders_today": orders_today,
            "new_users_today": new_users_today,
            "new_stores_today": new_stores_today,
        }
    
    async def update_platform_daily_analytics(self) -> None:
        """Update platform daily analytics (run as scheduled job)."""
        today = date.today()
        
        # Calculate metrics
        total_users = await self.db.scalar(select(func.count(User.id))) or 0
        new_users = await self.db.scalar(
            select(func.count(User.id)).where(func.date(User.created_at) == today)
        ) or 0
        
        active_stores = await self.db.scalar(
            select(func.count(Store.id)).where(Store.is_live == True)
        ) or 0
        
        new_stores = await self.db.scalar(
            select(func.count(Store.id)).where(func.date(Store.created_at) == today)
        ) or 0
        
        total_orders = await self.db.scalar(
            select(func.count(Order.id)).where(func.date(Order.created_at) == today)
        ) or 0
        
        revenue_result = await self.db.execute(
            select(func.sum(Order.total_amount)).where(func.date(Order.created_at) == today)
        )
        total_revenue = revenue_result.scalar() or 0
        
        # MRR from active subscriptions
        mrr_result = await self.db.execute(
            select(func.sum(Plan.price_inr)).select_from(
                Subscription.__table__.join(Plan, Subscription.plan_id == Plan.id)
            ).where(Subscription.status == SubscriptionStatus.ACTIVE)
        )
        mrr = mrr_result.scalar() or 0
        
        # Churned stores (stores that went inactive today)
        churned = await self.db.scalar(
            select(func.count(Store.id)).where(
                Store.is_live == False,
                func.date(Store.updated_at) == today,
            )
        ) or 0
        
        # Upsert
        from sqlalchemy.dialects.postgresql import insert
        stmt = insert(PlatformAnalyticsDaily).values(
            date=today,
            total_users=total_users,
            new_users=new_users,
            active_stores=active_stores,
            new_stores=new_stores,
            total_orders=total_orders,
            total_revenue=total_revenue,
            mrr=mrr,
            arr=mrr * 12,
            churned_stores=churned,
        ).on_conflict_do_update(
            index_elements=["date"],
            set_={
                "total_users": total_users,
                "new_users": new_users,
                "active_stores": active_stores,
                "new_stores": new_stores,
                "total_orders": total_orders,
                "total_revenue": total_revenue,
                "mrr": mrr,
                "arr": mrr * 12,
                "churned_stores": churned,
                "updated_at": datetime.utcnow(),
            },
        )
        await self.db.execute(stmt)
        await self.db.flush()