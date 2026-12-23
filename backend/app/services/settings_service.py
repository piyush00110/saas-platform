"""Settings service."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.settings import PlatformSettings, ReservedSlug
from app.schemas.super_admin import PlatformSettingsUpdate


class SettingsService:
    """Settings service for platform configuration."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_platform_settings(self) -> PlatformSettings:
        """Get platform settings (single row)."""
        result = await self.db.execute(
            select(PlatformSettings).where(PlatformSettings.id == 1)
        )
        settings = result.scalar_one_or_none()
        
        if not settings:
            # Create default settings
            settings = PlatformSettings(id=1)
            self.db.add(settings)
            await self.db.flush()
            await self.db.refresh(settings)
        
        return settings
    
    async def update_platform_settings(
        self,
        data: PlatformSettingsUpdate,
        actor_id: Optional[UUID] = None,
    ) -> PlatformSettings:
        """Update platform settings."""
        settings = await self.get_platform_settings()
        
        old_values = {
            "site_name": settings.site_name,
            "site_description": settings.site_description,
            "logo_url": settings.logo_url,
            "favicon_url": settings.favicon_url,
            "default_currency": settings.default_currency,
            "supported_currencies": settings.supported_currencies,
            "maintenance_mode": settings.maintenance_mode,
            "maintenance_message": settings.maintenance_message,
            "social_links": settings.social_links,
            "seo_global": settings.seo_global,
        }
        
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(settings, field, value)
        
        settings.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(settings)
        
        # Log audit
        new_values = {k: getattr(settings, k) for k in old_values.keys()}
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="platform.settings.updated",
            entity_type="platform_settings",
            entity_id=None,
            old_values=old_values,
            new_values=new_values,
        )
        
        return settings
    
    async def get_reserved_slugs(self) -> List[ReservedSlug]:
        """Get all reserved slugs."""
        result = await self.db.execute(
            select(ReservedSlug).order_by(ReservedSlug.slug)
        )
        return result.scalars().all()
    
    async def add_reserved_slug(self, slug: str, reason: str, actor_id: Optional[UUID] = None) -> ReservedSlug:
        """Add a reserved slug."""
        result = await self.db.execute(
            select(ReservedSlug).where(ReservedSlug.slug == slug)
        )
        if result.scalar_one_or_none():
            raise ValueError(f"Slug {slug} already reserved")
        
        reserved = ReservedSlug(slug=slug, reason=reason)
        self.db.add(reserved)
        await self.db.flush()
        return reserved
    
    async def remove_reserved_slug(self, slug: str, actor_id: Optional[UUID] = None) -> bool:
        """Remove a reserved slug."""
        result = await self.db.execute(
            select(ReservedSlug).where(ReservedSlug.slug == slug)
        )
        reserved = result.scalar_one_or_none()
        if not reserved:
            return False
        
        await self.db.delete(reserved)
        await self.db.flush()
        return True
    
    async def is_slug_reserved(self, slug: str) -> bool:
        """Check if slug is reserved."""
        result = await self.db.execute(
            select(ReservedSlug).where(ReservedSlug.slug == slug)
        )
        return result.scalar_one_or_none() is not None