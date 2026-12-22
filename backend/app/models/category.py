"""Category model."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID, uuid4

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Integer,
    Boolean,
    ForeignKey,
    Index,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB

from app.core.database import Base


class Category(Base):
    """Product category model."""
    __tablename__ = "categories"
    
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    store_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    seo_json: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    
    # Relationships
    store: Mapped["Store"] = relationship("Store", back_populates="categories", lazy="selectin")
    parent: Mapped[Optional["Category"]] = relationship("Category", remote_side=[id], back_populates="children", lazy="selectin")
    children: Mapped[List["Category"]] = relationship("Category", back_populates="parent", lazy="dynamic")
    products: Mapped[List["Product"]] = relationship(
        "Product",
        back_populates="category",
        lazy="dynamic",
    )
    
    # Constraints
    __table_args__ = (
        Index("ix_categories_store_slug", "store_id", "slug", unique=True),
        Index("ix_categories_store_parent", "store_id", "parent_id"),
    )
    
    def __repr__(self) -> str:
        return f"<Category(id={self.id}, name={self.name}, store_id={self.store_id})>"