"""Store service."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, ConflictError, ValidationError, DomainError
from app.models.store import Store, StoreStaff, DomainStatus
from app.models.user import User
from app.schemas.store import StoreCreate, StoreUpdate, StoreThemeConfig, StoreSEOConfig, SubdomainCheck, CustomDomainRequest
from app.schemas.base import PaginationParams, PaginatedResponse


class StoreService:
    """Store service for managing tenant stores."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, store_id: UUID) -> Optional[Store]:
        """Get store by ID."""
        result = await self.db.execute(
            select(Store)
            .options(selectinload(Store.owner), selectinload(Store.subscription))
            .where(Store.id == store_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_slug(self, slug: str) -> Optional[Store]:
        """Get store by slug."""
        result = await self.db.execute(
            select(Store).where(Store.slug == slug)
        )
        return result.scalar_one_or_none()
    
    async def get_by_custom_domain(self, domain: str) -> Optional[Store]:
        """Get store by custom domain."""
        result = await self.db.execute(
            select(Store).where(Store.custom_domain == domain.lower())
        )
        return result.scalar_one_or_none()
    
    async def get_by_owner(self, owner_id: UUID) -> List[Store]:
        """Get all stores owned by user."""
        result = await self.db.execute(
            select(Store).where(Store.owner_id == owner_id)
        )
        return result.scalars().all()
    
    async def create(self, owner_id: UUID, data: StoreCreate, actor_id: Optional[UUID] = None) -> Store:
        """Create a new store."""
        # Check slug availability
        existing = await self.get_by_slug(data.slug)
        if existing:
            raise ConflictError("Subdomain already taken", details={"slug": data.slug})
        
        # Check reserved slugs
        from app.models.settings import ReservedSlug
        result = await self.db.execute(
            select(ReservedSlug).where(ReservedSlug.slug == data.slug)
        )
        if result.scalar_one_or_none():
            raise ConflictError("This subdomain is reserved", details={"slug": data.slug})
        
        # Validate slug format
        import re
        if not re.match(r"^[a-z0-9]([a-z0-9-]{1,61}[a-z0-9])?$", data.slug):
            raise ValidationError("Invalid subdomain format")
        
        # Check owner exists
        from app.services.user_service import UserService
        user_service = UserService(self.db)
        owner = await user_service.get_by_id(owner_id)
        if not owner:
            raise NotFoundError("User", str(owner_id))
        
        store = Store(
            owner_id=owner_id,
            name=data.name,
            slug=data.slug.lower(),
            theme_config_json=data.theme_config_json.model_dump(),
            seo_json=data.seo_json.model_dump(),
            currency=data.currency,
            timezone=data.timezone,
            locale=data.locale,
        )
        
        self.db.add(store)
        await self.db.flush()
        await self.db.refresh(store)
        
        # Update user role if needed
        if owner.role.value == "customer":
            owner.role = "store_admin"
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id or owner_id,
            action="store.created",
            entity_type="store",
            entity_id=store.id,
            new_values={
                "name": store.name,
                "slug": store.slug,
                "owner_id": str(owner_id),
            },
        )
        
        return store
    
    async def update(self, store_id: UUID, data: StoreUpdate, actor_id: Optional[UUID] = None) -> Store:
        """Update store."""
        store = await self.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        old_values = {
            "name": store.name,
            "theme_config_json": store.theme_config_json,
            "seo_json": store.seo_json,
            "currency": store.currency,
            "timezone": store.timezone,
            "locale": store.locale,
            "maintenance_mode": store.maintenance_mode,
        }
        
        update_data = data.model_dump(exclude_unset=True)
        
        # Handle nested objects
        if "theme_config_json" in update_data and isinstance(update_data["theme_config_json"], StoreThemeConfig):
            update_data["theme_config_json"] = update_data["theme_config_json"].model_dump()
        if "seo_json" in update_data and isinstance(update_data["seo_json"], StoreSEOConfig):
            update_data["seo_json"] = update_data["seo_json"].model_dump()
        
        for field, value in update_data.items():
            setattr(store, field, value)
        
        store.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(store)
        
        # Log audit
        new_values = {k: getattr(store, k) for k in old_values.keys()}
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="store.updated",
            entity_type="store",
            entity_id=store.id,
            old_values=old_values,
            new_values=new_values,
        )
        
        return store
    
    async def delete(self, store_id: UUID, actor_id: Optional[UUID] = None) -> None:
        """Delete store (soft delete)."""
        store = await self.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        store.is_live = False
        store.maintenance_mode = True
        store.updated_at = datetime.utcnow()
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="store.deleted",
            entity_type="store",
            entity_id=store.id,
            old_values={"is_live": True, "maintenance_mode": False},
            new_values={"is_live": False, "maintenance_mode": True},
        )
    
    async def check_subdomain(self, slug: str) -> SubdomainCheck:
        """Check subdomain availability."""
        # Check reserved
        from app.models.settings import ReservedSlug
        result = await self.db.execute(
            select(ReservedSlug).where(ReservedSlug.slug == slug)
        )
        reserved = result.scalar_one_or_none() is not None
        
        # Check existing stores
        existing = await self.get_by_slug(slug)
        available = existing is None and not reserved
        
        return SubdomainCheck(slug=slug, available=available, reserved=reserved)
    
    async def request_custom_domain(
        self,
        store_id: UUID,
        data: CustomDomainRequest,
        actor_id: Optional[UUID] = None,
    ) -> Store:
        """Request custom domain for store."""
        store = await self.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        # Check if custom domain already in use
        existing = await self.get_by_custom_domain(data.normalized_domain)
        if existing and existing.id != store_id:
            raise ConflictError("Custom domain already in use", details={"domain": data.normalized_domain})
        
        # Verify domain ownership (placeholder - would check DNS in production)
        # For now, just set pending
        old_domain = store.custom_domain
        store.custom_domain = data.normalized_domain
        store.domain_status = DomainStatus.PENDING
        store.updated_at = datetime.utcnow()
        
        await self.db.flush()
        await self.db.refresh(store)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="store.custom_domain.requested",
            entity_type="store",
            entity_id=store.id,
            old_values={"custom_domain": old_domain},
            new_values={"custom_domain": store.custom_domain, "domain_status": store.domain_status.value},
        )
        
        return store
    
    async def verify_custom_domain(self, store_id: UUID, actor_id: Optional[UUID] = None) -> Store:
        """Verify custom domain (check DNS)."""
        store = await self.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        if not store.custom_domain:
            raise DomainError("No custom domain configured")
        
        # In production, check DNS records here
        # For now, just mark as active
        store.domain_status = DomainStatus.ACTIVE
        store.domain_verified_at = datetime.utcnow()
        store.updated_at = datetime.utcnow()
        
        await self.db.flush()
        await self.db.refresh(store)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="store.custom_domain.verified",
            entity_type="store",
            entity_id=store.id,
            old_values={"domain_status": DomainStatus.PENDING.value},
            new_values={"domain_status": DomainStatus.ACTIVE.value, "verified_at": store.domain_verified_at.isoformat()},
        )
        
        return store
    
    async def revoke_custom_domain(self, store_id: UUID, actor_id: Optional[UUID] = None) -> Store:
        """Revoke custom domain."""
        store = await self.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        old_domain = store.custom_domain
        store.custom_domain = None
        store.domain_status = DomainStatus.PENDING
        store.domain_verified_at = None
        store.domain_ssl_enabled = False
        store.updated_at = datetime.utcnow()
        
        await self.db.flush()
        await self.db.refresh(store)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="store.custom_domain.revoked",
            entity_type="store",
            entity_id=store.id,
            old_values={"custom_domain": old_domain, "domain_status": store.domain_status.value},
            new_values={"custom_domain": None, "domain_status": DomainStatus.PENDING.value},
        )
        
        return store
    
    async def list_stores(
        self,
        pagination: PaginationParams,
        owner_id: Optional[UUID] = None,
        is_live: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> PaginatedResponse[Store]:
        """List stores with filters."""
        query = select(Store).options(selectinload(Store.owner), selectinload(Store.subscription))
        
        if owner_id:
            query = query.where(Store.owner_id == owner_id)
        if is_live is not None:
            query = query.where(Store.is_live == is_live)
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Store.name.ilike(search_term),
                    Store.slug.ilike(search_term),
                    Store.custom_domain.ilike(search_term),
                )
            )
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(Store.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        stores = result.scalars().all()
        
        return PaginatedResponse.create(stores, total, pagination)
    
    async def activate_store(self, store_id: UUID, actor_id: Optional[UUID] = None) -> Store:
        """Activate store (make it live)."""
        store = await self.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        store.is_live = True
        store.updated_at = datetime.utcnow()
        
        await self.db.flush()
        await self.db.refresh(store)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="store.activated",
            entity_type="store",
            entity_id=store.id,
            old_values={"is_live": False},
            new_values={"is_live": True},
        )
        
        return store
    
    async def add_staff(
        self,
        store_id: UUID,
        user_id: UUID,
        role: str = "staff",
        permissions: Optional[dict] = None,
        invited_by: Optional[UUID] = None,
    ) -> StoreStaff:
        """Add staff member to store."""
        store = await self.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        from app.services.user_service import UserService
        user_service = UserService(self.db)
        user = await user_service.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        
        # Check if already staff
        result = await self.db.execute(
            select(StoreStaff).where(
                and_(StoreStaff.store_id == store_id, StoreStaff.user_id == user_id)
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise ConflictError("User is already a staff member")
        
        # Check staff limit
        from app.services.subscription_service import SubscriptionService
        sub_service = SubscriptionService(self.db)
        if store.subscription_id:
            subscription = await sub_service.get_by_id(store.subscription_id)
            if subscription:
                current_staff = await self.db.scalar(
                    select(func.count(StoreStaff.id)).where(StoreStaff.store_id == store_id)
                )
                if current_staff >= subscription.plan.max_staff_accounts:
                    raise ValidationError("Staff limit reached for current plan")
        
        staff = StoreStaff(
            store_id=store_id,
            user_id=user_id,
            role=role,
            permissions=permissions or {},
            invited_by=invited_by,
        )
        
        self.db.add(staff)
        await self.db.flush()
        await self.db.refresh(staff)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=invited_by,
            action="store.staff.added",
            entity_type="store_staff",
            entity_id=staff.id,
            new_values={"store_id": str(store_id), "user_id": str(user_id), "role": role},
        )
        
        return staff