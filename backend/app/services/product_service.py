"""Product service."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, ConflictError, ValidationError, StoreLimitError
from app.models.product import Product, ProductImage
from app.models.category import Category
from app.models.store import Store
from app.schemas.product import ProductCreate, ProductUpdate, ProductVariant
from app.schemas.base import PaginationParams, PaginatedResponse


def _serialize_product_data(data: ProductCreate | ProductUpdate, exclude_unset: bool = False) -> dict:
    """Dump product payload so JSON columns hold plain JSON-serializable values."""
    dump = data.model_dump(exclude_unset=exclude_unset)
    if "variants_json" in dump and dump["variants_json"] is not None:
        variants = []
        for variant in dump["variants_json"]:
            if isinstance(variant, ProductVariant):
                variants.append(variant.model_dump(mode="json"))
            elif hasattr(variant, "model_dump"):
                variants.append(variant.model_dump(mode="json"))
            else:
                variants.append(variant)
        dump["variants_json"] = variants
    if "images_json" in dump and dump["images_json"] is not None:
        dump["images_json"] = [str(url) for url in dump["images_json"]]
    return dump


class ProductService:
    """Product service for managing products."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, product_id: UUID, store_id: Optional[UUID] = None) -> Optional[Product]:
        """Get product by ID."""
        query = select(Product).where(Product.id == product_id)
        if store_id:
            query = query.where(Product.store_id == store_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_by_slug(self, store_id: UUID, slug: str) -> Optional[Product]:
        """Get product by slug within store."""
        result = await self.db.execute(
            select(Product).where(
                Product.store_id == store_id,
                Product.slug == slug,
            )
        )
        return result.scalar_one_or_none()
    
    async def create(self, store_id: UUID, data: ProductCreate, actor_id: Optional[UUID] = None) -> Product:
        """Create a new product."""
        # Verify store exists
        from app.services.store_service import StoreService
        store_service = StoreService(self.db)
        store = await store_service.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        
        # Check subscription limits
        if store.subscription_id:
            from app.services.subscription_service import SubscriptionService
            sub_service = SubscriptionService(self.db)
            subscription = await sub_service.get_by_id(store.subscription_id)
            if subscription:
                current_products = await self.db.scalar(
                    select(func.count(Product.id)).where(Product.store_id == store_id)
                )
                if current_products >= subscription.plan.max_products:
                    raise StoreLimitError("Products", current_products, subscription.plan.max_products)
        
        # Check slug uniqueness
        existing = await self.get_by_slug(store_id, data.slug)
        if existing:
            raise ConflictError("Product slug already exists", details={"slug": data.slug})
        
        # Verify category if provided
        if data.category_id:
            from app.services.category_service import CategoryService
            cat_service = CategoryService(self.db)
            category = await cat_service.get_by_id(data.category_id, store_id)
            if not category:
                raise NotFoundError("Category", str(data.category_id))
        
        product_data = _serialize_product_data(data)
        product = Product(
            store_id=store_id,
            **product_data,
        )
        
        self.db.add(product)
        await self.db.flush()
        await self.db.refresh(product)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="product.created",
            entity_type="product",
            entity_id=product.id,
            new_values={"name": product.name, "slug": product.slug, "price": product.price},
        )
        
        return product
    
    async def update(self, product_id: UUID, store_id: UUID, data: ProductUpdate, actor_id: Optional[UUID] = None) -> Product:
        """Update product."""
        product = await self.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product", str(product_id))
        
        old_values = {
            "name": product.name,
            "slug": product.slug,
            "description": product.description,
            "short_description": product.short_description,
            "price": product.price,
            "compare_at_price": product.compare_at_price,
            "cost_price": product.cost_price,
            "sku": product.sku,
            "barcode": product.barcode,
            "track_inventory": product.track_inventory,
            "quantity": product.quantity,
            "low_stock_threshold": product.low_stock_threshold,
            "allow_backorder": product.allow_backorder,
            "variants_json": product.variants_json,
            "images_json": product.images_json,
            "category_id": str(product.category_id) if product.category_id else None,
            "is_active": product.is_active,
            "is_featured": product.is_featured,
            "seo_json": product.seo_json,
        }
        
        update_data = _serialize_product_data(data, exclude_unset=True)
        
        # Check slug uniqueness if changed
        if "slug" in update_data:
            existing = await self.get_by_slug(store_id, update_data["slug"])
            if existing and existing.id != product_id:
                raise ConflictError("Product slug already exists", details={"slug": update_data["slug"]})
        
        # Verify category if changed
        if "category_id" in update_data and update_data["category_id"]:
            from app.services.category_service import CategoryService
            cat_service = CategoryService(self.db)
            category = await cat_service.get_by_id(update_data["category_id"], store_id)
            if not category:
                raise NotFoundError("Category", str(update_data["category_id"]))
        
        for field, value in update_data.items():
            setattr(product, field, value)
        
        # Set published_at if activating for first time
        if "is_active" in update_data and update_data["is_active"] and not product.published_at:
            product.published_at = datetime.utcnow()
        
        product.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(product)
        
        # Log audit
        new_values = {k: getattr(product, k) for k in old_values.keys()}
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="product.updated",
            entity_type="product",
            entity_id=product.id,
            old_values=old_values,
            new_values=new_values,
        )
        
        return product
    
    async def delete(self, product_id: UUID, store_id: UUID, actor_id: Optional[UUID] = None) -> None:
        """Delete product."""
        product = await self.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product", str(product_id))
        
        # Check for orders referencing this product (portable across PG & SQLite)
        from app.models.order import Order
        result = await self.db.execute(
            select(Order.items_json).where(Order.store_id == store_id)
        )
        product_key = str(product_id)
        referenced = any(
            isinstance(items, list) and any(str(item.get("product_id")) == product_key for item in items)
            for items in result.scalars().all()
        )
        if referenced:
            # Soft delete - just deactivate
            product.is_active = False
            product.updated_at = datetime.utcnow()
            await self.db.flush()
        else:
            # Hard delete if no orders
            await self.db.delete(product)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="product.deleted",
            entity_type="product",
            entity_id=product.id,
            old_values={"name": product.name, "slug": product.slug},
        )
    
    async def list_products(
        self,
        store_id: UUID,
        pagination: PaginationParams,
        category_id: Optional[UUID] = None,
        is_active: Optional[bool] = None,
        is_featured: Optional[bool] = None,
        search: Optional[str] = None,
        low_stock: bool = False,
    ) -> "PaginatedResponse[Product]":
        """List products with filters."""
        query = select(Product).where(Product.store_id == store_id)
        
        if category_id:
            query = query.where(Product.category_id == category_id)
        if is_active is not None:
            query = query.where(Product.is_active == is_active)
        if is_featured is not None:
            query = query.where(Product.is_featured == is_featured)
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Product.name.ilike(search_term),
                    Product.description.ilike(search_term),
                    Product.sku.ilike(search_term),
                )
            )
        if low_stock:
            query = query.where(
                and_(
                    Product.track_inventory == True,
                    Product.quantity <= Product.low_stock_threshold,
                )
            )
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(Product.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        products = result.scalars().all()
        
        return PaginatedResponse.create(products, total, pagination)
    
    async def update_inventory(self, product_id: UUID, store_id: UUID, quantity_change: int, actor_id: Optional[UUID] = None) -> Product:
        """Update product inventory."""
        product = await self.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product", str(product_id))
        
        if not product.track_inventory:
            raise ValidationError("Product does not track inventory")
        
        new_quantity = product.quantity + quantity_change
        if new_quantity < 0 and not product.allow_backorder:
            raise ValidationError("Insufficient inventory")
        
        product.quantity = new_quantity
        product.updated_at = datetime.utcnow()
        
        await self.db.flush()
        await self.db.refresh(product)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="product.inventory_updated",
            entity_type="product",
            entity_id=product.id,
            old_values={"quantity": product.quantity - quantity_change},
            new_values={"quantity": new_quantity},
        )
        
        return product
    
    async def add_image(
        self,
        product_id: UUID,
        store_id: UUID,
        url: str,
        alt_text: Optional[str] = None,
        is_primary: bool = False,
        actor_id: Optional[UUID] = None,
    ) -> ProductImage:
        """Add image to product."""
        product = await self.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product", str(product_id))
        
        # If setting as primary, unset other primary images
        if is_primary:
            result = await self.db.execute(
                select(ProductImage).where(
                    ProductImage.product_id == product_id,
                    ProductImage.is_primary == True,
                )
            )
            existing_primary = result.scalar_one_or_none()
            if existing_primary:
                existing_primary.is_primary = False
        
        # Get next sort order
        result = await self.db.execute(
            select(func.coalesce(func.max(ProductImage.sort_order), -1))
            .where(ProductImage.product_id == product_id)
        )
        max_sort = result.scalar() or -1
        
        image = ProductImage(
            product_id=product_id,
            url=url,
            alt_text=alt_text,
            sort_order=max_sort + 1,
            is_primary=is_primary,
        )
        
        self.db.add(image)
        await self.db.flush()
        await self.db.refresh(image)
        
        # Update product's images_json if needed
        # (This is denormalized for performance)
        
        return image
    
    async def get_public_products(
        self,
        store_id: UUID,
        pagination: PaginationParams,
        category_id: Optional[UUID] = None,
        search: Optional[str] = None,
        min_price: Optional[int] = None,
        max_price: Optional[int] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> "PaginatedResponse[Product]":
        """Get public-facing products for storefront."""
        query = select(Product).where(
            Product.store_id == store_id,
            Product.is_active == True,
        )
        
        if category_id:
            query = query.where(Product.category_id == category_id)
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Product.name.ilike(search_term),
                    Product.description.ilike(search_term),
                )
            )
        if min_price is not None:
            query = query.where(Product.price >= min_price)
        if max_price is not None:
            query = query.where(Product.price <= max_price)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply sorting
        sort_column = getattr(Product, sort_by, Product.created_at)
        if sort_order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())
        
        # Apply pagination
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        products = result.scalars().all()
        
        return PaginatedResponse.create(products, total, pagination)