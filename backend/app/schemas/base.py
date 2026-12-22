"""Base schemas and common response types."""
from datetime import datetime
from typing import Generic, TypeVar, Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict
from pydantic.generics import GenericModel


class BaseSchema(BaseModel):
    """Base schema with common configuration."""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        use_enum_values=True,
        json_schema_extra={},
    )


class TimestampMixin(BaseSchema):
    """Mixin for created_at/updated_at timestamps."""
    created_at: datetime
    updated_at: datetime


class IDMixin(BaseSchema):
    """Mixin for UUID id field."""
    id: UUID


# Pagination
class PaginationParams(BaseModel):
    """Pagination parameters."""
    page: int = Field(default=1, ge=1, description="Page number")
    per_page: int = Field(default=20, ge=1, le=100, description="Items per page")
    
    @property
    def offset(self) -> int:
        return (self.page - 1) * self.per_page


class SortParams(BaseModel):
    """Sorting parameters."""
    sort_by: Optional[str] = Field(default=None, description="Field to sort by")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$", description="Sort order")


class FilterParams(BaseModel):
    """Generic filter parameters."""
    filters: Dict[str, Any] = Field(default_factory=dict)


T = TypeVar("T")


class PaginatedResponse(GenericModel, Generic[T]):
    """Paginated response wrapper."""
    items: List[T]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool
    
    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        pagination: PaginationParams,
    ) -> "PaginatedResponse[T]":
        total_pages = (total + pagination.per_page - 1) // pagination.per_page
        return cls(
            items=items,
            total=total,
            page=pagination.page,
            per_page=pagination.per_page,
            total_pages=total_pages,
            has_next=pagination.page < total_pages,
            has_prev=pagination.page > 1,
        )


# Standard responses
class ErrorDetail(BaseModel):
    """Error detail."""
    code: str
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Standard error response."""
    error: ErrorDetail


class SuccessResponse(BaseModel):
    """Standard success response."""
    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None