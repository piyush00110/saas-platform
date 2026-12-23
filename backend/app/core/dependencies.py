"""FastAPI dependencies for authentication, authorization, and common operations."""
from typing import Optional, Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_token, verify_token_type, TokenPayload
from app.core.exceptions import AuthenticationError, AuthorizationError, NotFoundError
from app.services.user_service import UserService
from app.services.store_service import StoreService


settings = get_settings()

# Security scheme
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenPayload:
    """Get current authenticated user from JWT token."""
    if not credentials:
        raise AuthenticationError("Authentication required")
    
    token = credentials.credentials
    payload = decode_token(token)
    
    if not payload:
        raise AuthenticationError("Invalid or expired token")
    
    if not verify_token_type(payload, "access"):
        raise AuthenticationError("Invalid token type")
    
    token_data = TokenPayload(payload)
    
    if token_data.is_expired:
        raise AuthenticationError("Token has expired")
    
    # Verify user exists and is active
    user_service = UserService(db)
    user = await user_service.get_by_id(token_data.user_id)
    
    if not user:
        raise AuthenticationError("User not found")
    
    if user.status != "active":
        raise AuthenticationError("Account is not active")
    
    return token_data


async def get_current_super_admin(
    current_user: Annotated[TokenPayload, Depends(get_current_user)],
) -> TokenPayload:
    """Ensure current user is a super admin."""
    if not current_user.is_super_admin:
        raise AuthorizationError("Super admin access required")
    return current_user


async def get_current_store_admin(
    current_user: Annotated[TokenPayload, Depends(get_current_user)],
) -> TokenPayload:
    """Ensure current user is a store admin or super admin."""
    if not (current_user.is_store_admin or current_user.is_super_admin):
        raise AuthorizationError("Store admin access required")
    return current_user


async def get_store_context(
    current_user: Annotated[TokenPayload, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    store_id: Optional[UUID] = None,
) -> UUID:
    """
    Get store ID from context.
    For store admins, uses their store_id from token.
    For super admins, requires store_id parameter or header.
    """
    if current_user.is_super_admin:
        if not store_id:
            raise AuthorizationError("Super admin must specify store_id")
        # Verify store exists
        store_service = StoreService(db)
        store = await store_service.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store", str(store_id))
        return store_id
    
    # Store admin - use store_id from token
    if not current_user.store_id:
        raise AuthorizationError("No store associated with this user")
    
    return current_user.store_uuid


# Optional authentication (for public endpoints that can benefit from auth)
async def get_optional_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Optional[TokenPayload]:
    """Get current user if authenticated, otherwise None."""
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials, db)
    except (AuthenticationError, AuthorizationError):
        return None


# Rate limiting dependency
class RateLimiter:
    """Rate limiting dependency."""
    
    def __init__(self, requests: int = 100, window_seconds: int = 60):
        self.requests = requests
        self.window_seconds = window_seconds
    
    async def __call__(
        self,
        request: Request,
        current_user: Annotated[Optional[TokenPayload], Depends(get_optional_user)],
    ) -> None:
        if settings.ENVIRONMENT == "development" and settings.DEV_MOCK_PAYMENTS:
            return
        
        # Use user ID if authenticated, otherwise IP
        identifier = str(current_user.user_id) if current_user else request.client.host
        endpoint = f"{request.method}:{request.url.path}"
        
        # This would integrate with Redis in production
        # For now, just log
        pass


# Pagination dependencies
class PaginationParams:
    """Pagination parameters."""
    
    def __init__(
        self,
        page: int = 1,
        per_page: int = 20,
        max_per_page: int = 100,
    ):
        self.page = max(1, page)
        self.per_page = min(max(1, per_page), max_per_page)
        self.offset = (self.page - 1) * self.per_page


def get_pagination(
    page: int = 1,
    per_page: int = 20,
) -> PaginationParams:
    """Get pagination parameters."""
    return PaginationParams(page=page, per_page=per_page)


# Sorting dependencies
class SortParams:
    """Sorting parameters."""
    
    def __init__(
        self,
        sort_by: Optional[str] = None,
        sort_order: str = "desc",
    ):
        self.sort_by = sort_by
        self.sort_order = sort_order.lower() if sort_order.lower() in ("asc", "desc") else "desc"


def get_sort(
    sort_by: Optional[str] = None,
    sort_order: str = "desc",
) -> SortParams:
    """Get sorting parameters."""
    return SortParams(sort_by=sort_by, sort_order=sort_order)


# Filter dependencies
class FilterParams:
    """Generic filter parameters."""
    
    def __init__(self, **filters):
        self.filters = {k: v for k, v in filters.items() if v is not None}


def get_filters(**filters) -> FilterParams:
    """Get filter parameters."""
    return FilterParams(**filters)