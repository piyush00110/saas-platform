"""User service."""
from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token
from app.core.exceptions import NotFoundError, ConflictError, ValidationError
from app.models.user import User, UserRole, UserStatus
from app.schemas.user import UserCreate, UserUpdate
from app.schemas.auth import TokenResponse
from app.schemas.base import PaginationParams, PaginatedResponse


class UserService:
    """User service for managing users."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        """Get user by ID."""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_by_id_with_relations(self, user_id: UUID) -> Optional[User]:
        """Get user with relationships loaded."""
        result = await self.db.execute(
            select(User)
            .options(
                selectinload(User.owned_stores),
                selectinload(User.subscriptions),
            )
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def create_user_with_status(
        self,
        email: str,
        password: str,
        name: str,
        phone: Optional[str] = None,
        status: UserStatus = UserStatus.PENDING_VERIFICATION,
    ) -> User:
        """Create a customer account with a specific status (used by signup)."""
        existing = await self.get_by_email(email)
        if existing:
            raise ConflictError("Email already registered", details={"email": email})

        user = User(
            email=email,
            password_hash=get_password_hash(password),
            name=name,
            phone=phone,
            role=UserRole.CUSTOMER,
            status=status,
            email_verified_at=datetime.utcnow() if status == UserStatus.ACTIVE else None,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def create(self, data: UserCreate, actor_id: Optional[UUID] = None) -> User:
        """Create a new user."""
        # Check if email exists
        existing = await self.get_by_email(data.email)
        if existing:
            raise ConflictError("Email already registered", details={"email": data.email})
        
        # Hash password
        password_hash = get_password_hash(data.password)
        
        user = User(
            email=data.email,
            password_hash=password_hash,
            name=data.name,
            phone=data.phone,
            timezone=data.timezone,
            locale=data.locale,
            role=data.role,
            status=data.status,
            email_verified_at=datetime.utcnow() if data.status == UserStatus.ACTIVE else None,
        )
        
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        
        # Log audit
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="user.created",
            entity_type="user",
            entity_id=user.id,
            new_values={"email": user.email, "name": user.name, "role": user.role.value},
        )
        
        return user
    
    async def update(self, user_id: UUID, data: UserUpdate, actor_id: Optional[UUID] = None) -> User:
        """Update user."""
        user = await self.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        
        old_values = {
            "name": user.name,
            "phone": user.phone,
            "timezone": user.timezone,
            "locale": user.locale,
            "avatar_url": user.avatar_url,
            "role": user.role.value,
            "status": user.status.value,
        }
        
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(user)
        
        # Log audit
        new_values = {
            "name": user.name,
            "phone": user.phone,
            "timezone": user.timezone,
            "locale": user.locale,
            "avatar_url": user.avatar_url,
            "role": user.role.value,
            "status": user.status.value,
        }
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="user.updated",
            entity_type="user",
            entity_id=user.id,
            old_values=old_values,
            new_values=new_values,
        )
        
        return user
    
    async def delete(self, user_id: UUID, actor_id: Optional[UUID] = None) -> None:
        """Delete user (soft delete by setting status to banned)."""
        user = await self.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        
        user.status = UserStatus.BANNED
        user.updated_at = datetime.utcnow()
        
        from app.services.audit_service import AuditService
        audit = AuditService(self.db)
        await audit.log(
            actor_id=actor_id,
            action="user.deleted",
            entity_type="user",
            entity_id=user.id,
            old_values={"status": "active"},
            new_values={"status": "banned"},
        )
    
    async def list_users(
        self,
        pagination: PaginationParams,
        role: Optional[UserRole] = None,
        status: Optional[UserStatus] = None,
        search: Optional[str] = None,
    ) -> "PaginatedResponse[User]":
        """List users with filters."""
        query = select(User)
        
        if role:
            query = query.where(User.role == role)
        if status:
            query = query.where(User.status == status)
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    User.email.ilike(search_term),
                    User.name.ilike(search_term),
                )
            )
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0
        
        # Apply pagination
        query = query.order_by(User.created_at.desc())
        query = query.offset(pagination.offset).limit(pagination.per_page)
        
        result = await self.db.execute(query)
        users = result.scalars().all()
        
        return PaginatedResponse.create(users, total, pagination)
    
    async def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password."""
        user = await self.get_by_email(email)
        if not user:
            return None
        
        if not verify_password(password, user.password_hash):
            # Increment failed attempts
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = datetime.utcnow() + timedelta(minutes=15)
            await self.db.flush()
            return None
        
        # Check if locked
        if user.locked_until and user.locked_until > datetime.utcnow():
            return None
        
        # Check status
        if user.status != UserStatus.ACTIVE:
            return None
        
        # Reset failed attempts on successful login
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.utcnow()
        await self.db.flush()
        
        return user
    
    async def create_tokens(self, user: User, store_id: Optional[UUID] = None) -> TokenResponse:
        """Create access and refresh tokens for user."""
        access_token = create_access_token(
            subject=user.id,
            role=user.role.value,
            store_id=store_id,
        )
        refresh_token = create_refresh_token(subject=user.id)
        
        from app.schemas.user import UserResponse
        user_response = UserResponse.model_validate(user)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=1440 * 60,  # 24 hours in seconds
            user=user_response,
        )
    
    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """Refresh access token using refresh token."""
        from app.core.security import decode_token, verify_token_type
        
        payload = decode_token(refresh_token)
        if not payload or not verify_token_type(payload, "refresh"):
            raise ValidationError("Invalid refresh token")
        
        user_id = UUID(payload["sub"])
        user = await self.get_by_id(user_id)
        if not user or user.status != UserStatus.ACTIVE:
            raise ValidationError("User not found or inactive")
        
        return await self.create_tokens(user)
    
    async def change_password(self, user_id: UUID, current_password: str, new_password: str) -> None:
        """Change user password."""
        user = await self.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        
        if not verify_password(current_password, user.password_hash):
            raise ValidationError("Current password is incorrect")
        
        user.password_hash = get_password_hash(new_password)
        user.updated_at = datetime.utcnow()
        await self.db.flush()
    
    async def reset_password(self, user_id: UUID, new_password: str) -> None:
        """Reset password after validating a reset token."""
        user = await self.get_by_id(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        
        user.password_hash = get_password_hash(new_password)
        user.failed_login_attempts = 0
        user.locked_until = None
        user.updated_at = datetime.utcnow()
        await self.db.flush()
    
    async def request_password_reset(self, email: str) -> None:
        """Request password reset (send email with reset link)."""
        from app.core.config import get_settings
        from app.core.security import create_password_reset_token
        from app.services.email_service import EmailService
        
        user = await self.get_by_email(email)
        if not user:
            return
        
        settings = get_settings()
        token = create_password_reset_token(user.id)
        reset_url = f"{settings.APP_URL}/reset-password?token={token}"
        await EmailService().send_password_reset(user.email, user.name, reset_url)
    
    async def verify_email(self, user_id: UUID) -> bool:
        """Mark a user's email as verified and activate the account."""
        user = await self.get_by_id(user_id)
        if not user or user.status != UserStatus.PENDING_VERIFICATION:
            return False
        
        user.status = UserStatus.ACTIVE
        user.email_verified_at = datetime.utcnow()
        user.updated_at = datetime.utcnow()
        await self.db.flush()
        return True