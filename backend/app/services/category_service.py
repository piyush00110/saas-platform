"""Category service."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, ConflictError, ValidationError
from app.models.category import Category
from app.models.store import Store
from app.schemas.product import CategoryCreate, CategoryUpdate
from app.schemas.base import PaginationParams, PaginatedResponse


class CategoryService:
    """Category service for managing product categories."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, category_id: UUID, store_id: Optional[UUID] = None) -> Optional[Category]:
        """Get category by ID."""
        query = select(Category).where(Category.id == category_id)
        if store_id:
            query = query.where(Category.store_id == store_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_slug(self, store_id: UUID, slug: str) -> Optional[Category]:
        """Get category by slug within store."""
        result = await self.db.execute(
            select(Category).where(
                Category.store_id == store_id,
                Category.slug == slug,
            )
        )
        return result.scalar_one_or_none()
    
    async def create(self, store_id: UUID, data: CategoryCreate, actor_id: Optional[UUID] = None) -> Category:
        """Create a new category."""
        # Verify store exists
        from app.services.store_service import StoreService
        store_service = StoreService(self.db)
        store = await store_service.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        # Check slug uniqueness within store
        existing = await self.get_by_slug(store_id, data.slug)
        if existing:
            raise ConflictError("Category slug already exists in this store", details={"slug": data.slug})
        
        # Check parent category if provided
        if data.parent_id:
            parent = await self.get_by_id(data.parent_id, store_id)
            if not parent:
                raise NotFoundError("Parent category", str(data.parent_id))
        
        category = Category(
            store_id=store_id,
            **data.model_dump(),
        )
        
        self.db.add(category)
        await self.db.flush()
        await self.db.refresh(category)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="category.created",
            entity_type="category",
            entity_id=category.id,
            new_values=data.model_dump(),
        )
        
        return category
    
    async def update(self, category_id: UUID, store_id: UUID, data: CategoryUpdate, actor_id: Optional[UUID] = None) -> Category:
        """Update category."""
        category = await self.get_by_id(category_id, store_id)
        if not category:
            raise NotFoundError("Category", str(category_id))
        
        old_values = {
            "name": category.name,
            "slug": category.slug,
            "description": category.description,
            "image_url": category.image_url,
            "parent_id": str(category.parent_id) if category.parent_id else None,
            "sort_order": category.sort_order,
            "is_active": category.is_active,
            "seo_json": category.seo_json,
        }
        
        update_data = data.model_dump(exclude_unset=True)
        
        # Check slug uniqueness if changed
        if "slug" in update_data:
            existing = await self.get_by_slug(store_id, update_data["slug"])
            if existing and existing.id != category_id:
                raise ConflictError("Category slug already exists in this store", details={"slug": update_data["slug"]})
        
        # Check parent category if changed
        if "parent_id" in update_data and update_data["parent_id"]:
            parent = await self.get_by_id(update_data["parent_id"], store_id)
            if not parent:
                raise NotFoundError("Parent category", str(update_data["parent_id"]))
            if parent.id == category_id:
                raise ValidationError("Category cannot be its own parent")
        
        for field, value in update_data.items():
            setattr(category, field, value)
        
        category.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(category)
        
        # Log audit
        new_values = {k: getattr(category, k) for k in old_values.keys()}
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="category.updated",
            entity_type="category",
            entity_id=category.id,
            old_values=old_values,
            new_values=new_values,
        )
        
        return category
    
    async def delete(self, category_id: UUID, store_id: UUID, actor_id: Optional[UUID] = None) -> None:
        """Delete category."""
        category = await self.get_by_id(category_id, store_id)
        if not category:
            raise NotFoundError("Category", str(category_id))
        
        # Check for child categories
        result = await self.db.execute(
            select(Category).where(Category.parent_id == category_id)
        )
        children = result.scalars().all()
        if children:
            raise ValidationError("Cannot delete category with child categories. Move or delete children first.")
        
        # Check for products
        from app.models.product import Product
        result = await self.db.execute(
            select(Product).where(Product.category_id == category_id)
        )
        products = result.scalars().all()
        if products:
            raise ValidationError("Cannot delete category with products. Move or delete products first.")
        
        await self.db.delete(category)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="category.deleted",
            entity_type="category",
            entity_id=category_id,
            old_values={"name": category.name, "slug": category.slug},
        )
    
    async def list_categories(
        self,
        store_id: UUID,
        pagination: PaginationParams,
        parent_id: Optional[UUID] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> "PaginatedResponse[Category]":
        """List categories with filters."""
        query = select(Category).where(Category.store_id == store_id)
        
        if parent_id is not None:
            query = query.where(Category.parent_id == parent_id)
        if is_active is not None:
            query = query.where(Category.is_active == is_active)
        if search:
            search_term = f"%{search}%"
            query = query.where(
                Category.name.ilike(search_term) | Category.description.ilike(search_term)
            )
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(Category.sort_order, Category.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        categories = result.scalars().all()
        
        return PaginatedResponse.create(categories, total, pagination)
    
    async def get_tree(self, store_id: UUID) -> List[Category]:
        """Get full category tree for store."""
        result = await self.db.execute(
            select(Category)
            .where(Category.store_id == store_id, Category.is_active == True)
            .order_by(Category.sort_order, Category.name)
        )
        return result.scalars().all()