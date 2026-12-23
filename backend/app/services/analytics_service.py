"""Analytics service (PostgreSQL & SQLite compatible)."""
from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import StoreAnalyticsDaily, PlatformAnalyticsDaily
from app.models.order import Order, OrderStatus, PaymentStatus as OrderPaymentStatus
from app.models.store import Store
from app.models.user import User, UserStatus
from app.models.plan import Plan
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
        return list(result.scalars().all())

    async def get_store_summary(
        self,
        store_id: UUID,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Get store analytics summary."""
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
            "avg_conversion_rate": round(float(avg_conversion), 4),
            "daily_data": [
                {
                    "date": a.date.isoformat(),
                    "visitors": a.visitors,
                    "sessions": a.sessions,
                    "pageviews": a.pageviews,
                    "orders": a.orders_count,
                    "revenue": a.revenue,
                    "conversion_rate": float(a.conversion_rate) if a.conversion_rate is not None else None,
                }
                for a in analytics
            ],
        }

    async def _get_or_create_store_daily(self, store_id: UUID, today: date) -> StoreAnalyticsDaily:
        """Fetch today's store analytics row, creating it when missing."""
        result = await self.db.execute(
            select(StoreAnalyticsDaily).where(
                and_(
                    StoreAnalyticsDaily.store_id == store_id,
                    StoreAnalyticsDaily.date == today,
                )
            )
        )
        row = result.scalar_one_or_none()
        if row is None:
            row = StoreAnalyticsDaily(store_id=store_id, date=today)
            self.db.add(row)
        return row

    async def record_store_visit(
        self,
        store_id: UUID,
        is_new_session: bool = True,
    ) -> None:
        """Record a store visit (called from storefront)."""
        today = date.today()
        row = await self._get_or_create_store_daily(store_id, today)
        row.visitors = (row.visitors or 0) + 1
        row.sessions = (row.sessions or 0) + (1 if is_new_session else 0)
        row.pageviews = (row.pageviews or 0) + 1
        row.updated_at = datetime.utcnow()
        await self.db.flush()

    async def record_pageview(self, store_id: UUID) -> None:
        """Record a pageview."""
        today = date.today()
        row = await self._get_or_create_store_daily(store_id, today)
        row.pageviews = (row.pageviews or 0) + 1
        row.updated_at = datetime.utcnow()
        await self.db.flush()

    async def record_order(self, store_id: UUID, order_total: int) -> None:
        """Record an order (called from order service)."""
        today = date.today()
        row = await self._get_or_create_store_daily(store_id, today)
        row.orders_count = (row.orders_count or 0) + 1
        row.revenue = (row.revenue or 0) + order_total
        row.updated_at = datetime.utcnow()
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
        return list(result.scalars().all())

    async def get_platform_summary(self, days: int = 30) -> Dict[str, Any]:
        """Get platform dashboard summary (matches DashboardStats schema)."""
        from app.models.payment import PlatformPayment, PaymentStatus as PlatformPaymentStatus

        today = date.today()
        month_start = datetime(today.year, today.month, 1)

        total_users = await self.db.scalar(select(func.count(User.id))) or 0
        active_users = await self.db.scalar(
            select(func.count(User.id)).where(User.status == UserStatus.ACTIVE)
        ) or 0
        new_users_today = await self.db.scalar(
            select(func.count(User.id)).where(func.date(User.created_at) == today)
        ) or 0
        new_users_this_month = await self.db.scalar(
            select(func.count(User.id)).where(User.created_at >= month_start)
        ) or 0

        total_stores = await self.db.scalar(select(func.count(Store.id))) or 0
        active_stores = await self.db.scalar(
            select(func.count(Store.id)).where(Store.is_live == True)
        ) or 0
        new_stores_today = await self.db.scalar(
            select(func.count(Store.id)).where(func.date(Store.created_at) == today)
        ) or 0
        churned_stores = await self.db.scalar(
            select(func.count(Store.id)).where(Store.is_live == False)
        ) or 0

        total_orders = await self.db.scalar(select(func.count(Order.id))) or 0
        orders_today = await self.db.scalar(
            select(func.count(Order.id)).where(func.date(Order.created_at) == today)
        ) or 0

        total_revenue = await self.db.scalar(
            select(func.coalesce(func.sum(PlatformPayment.amount), 0)).where(
                PlatformPayment.status == PlatformPaymentStatus.PAID
            )
        ) or 0
        revenue_today = await self.db.scalar(
            select(func.coalesce(func.sum(PlatformPayment.amount), 0)).where(
                PlatformPayment.status == PlatformPaymentStatus.PAID,
                func.date(PlatformPayment.created_at) == today,
            )
        ) or 0

        mrr = await self.db.scalar(
            select(func.coalesce(func.sum(Plan.price_inr), 0)).select_from(
                Subscription.__table__.join(Plan, Subscription.plan_id == Plan.id)
            ).where(Subscription.status == SubscriptionStatus.ACTIVE)
        ) or 0

        conversion_rate = round((total_orders / total_users) * 100, 2) if total_users else 0.0

        return {
            "total_users": int(total_users),
            "active_users": int(active_users),
            "new_users_today": int(new_users_today),
            "new_users_this_month": int(new_users_this_month),
            "total_stores": int(total_stores),
            "active_stores": int(active_stores),
            "new_stores_today": int(new_stores_today),
            "total_orders": int(total_orders),
            "orders_today": int(orders_today),
            "total_revenue": int(total_revenue),
            "revenue_today": int(revenue_today),
            "mrr": int(mrr),
            "arr": int(mrr) * 12,
            "churned_stores": int(churned_stores),
            "conversion_rate": float(conversion_rate),
        }

    async def update_platform_daily_analytics(self) -> None:
        """Update platform daily analytics (run as scheduled job)."""
        today = date.today()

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
        total_revenue = await self.db.scalar(
            select(func.coalesce(func.sum(Order.total_amount), 0)).where(
                func.date(Order.created_at) == today
            )
        ) or 0
        mrr = await self.db.scalar(
            select(func.coalesce(func.sum(Plan.price_inr), 0)).select_from(
                Subscription.__table__.join(Plan, Subscription.plan_id == Plan.id)
            ).where(Subscription.status == SubscriptionStatus.ACTIVE)
        ) or 0
        churned = await self.db.scalar(
            select(func.count(Store.id)).where(
                Store.is_live == False,
                func.date(Store.updated_at) == today,
            )
        ) or 0

        result = await self.db.execute(
            select(PlatformAnalyticsDaily).where(PlatformAnalyticsDaily.date == today)
        )
        row = result.scalar_one_or_none()
        if row is None:
            row = PlatformAnalyticsDaily(date=today)
            self.db.add(row)

        row.total_users = int(total_users)
        row.new_users = int(new_users)
        row.active_stores = int(active_stores)
        row.new_stores = int(new_stores)
        row.total_orders = int(total_orders)
        row.total_revenue = int(total_revenue)
        row.mrr = int(mrr)
        row.arr = int(mrr) * 12
        row.churned_stores = int(churned)
        row.updated_at = datetime.utcnow()
        await self.db.flush()
