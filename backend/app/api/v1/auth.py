"""Auth API routes."""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, get_optional_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_email_verification_token,
    decode_token,
    verify_token_type,
)
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    TokenResponse,
    RefreshTokenRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    EmailVerificationRequest,
)
from app.schemas.user import UserResponse
from app.schemas.base import ErrorResponse
from app.services.user_service import UserService
from app.services.email_service import EmailService


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: UserRegister,
    db: AsyncSession = Depends(get_db),
):
    """Register a new user."""
    user_service = UserService(db)
    
    # Create user with pending verification status
    from app.models.user import UserStatus
    from app.schemas.auth import UserRegister as UserRegisterSchema
    
    create_data = UserRegisterSchema(
        email=data.email,
        password=data.password,
        name=data.name,
        phone=data.phone,
    )
    # We'll manually create with pending status
    user = await user_service.create_user_with_status(
        email=data.email,
        password=data.password,
        name=data.name,
        phone=data.phone,
        status=UserStatus.PENDING_VERIFICATION,
    )
    
    # Send verification email
    email_service = EmailService()
    verification_token = create_email_verification_token(user.id)
    verification_url = f"{settings.APP_URL}/verify-email?token={verification_token}"
    await email_service.send_email_verification(user.email, user.name, verification_url)
    
    # Return tokens (user can login after verification)
    return await user_service.create_tokens(user)


@router.post("/login", response_model=TokenResponse)
async def login(
    data: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Login user."""
    user_service = UserService(db)
    user = await user_service.authenticate(data.email, data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    if user.status.value != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account not verified. Please check your email.",
        )
    
    # Get store_id if user is store_admin
    store_id = None
    if user.role.value == "store_admin":
        from app.services.store_service import StoreService
        store_service = StoreService(db)
        stores = await store_service.get_by_owner(user.id)
        if stores:
            store_id = stores[0].id
    
    tokens = await user_service.create_tokens(user, store_id)
    
    # Set refresh token as httpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=tokens.refresh_token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=30 * 24 * 60 * 60,  # 30 days
    )
    
    return tokens


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Refresh access token."""
    user_service = UserService(db)
    
    # Get refresh token from cookie or body
    refresh_token = request.refresh_token
    
    tokens = await user_service.refresh_tokens(refresh_token)
    
    # Set new refresh token cookie
    response.set_cookie(
        key="refresh_token",
        value=tokens.refresh_token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=30 * 24 * 60 * 60,
    )
    
    return tokens


@router.post("/logout")
async def logout(response: Response):
    """Logout user (clear cookie)."""
    response.delete_cookie(key="refresh_token", httponly=True, secure=settings.ENVIRONMENT == "production")
    return {"message": "Logged out successfully"}


@router.post("/forgot-password")
async def forgot_password(
    data: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
):
    """Request password reset."""
    user_service = UserService(db)
    await user_service.request_password_reset(data.email)
    
    # Always return success to prevent email enumeration
    return {"message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(
    data: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db),
):
    """Reset password with token."""
    # Verify token
    payload = decode_token(data.token)
    if not payload or not verify_token_type(payload, "password_reset"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    
    user_id = UUID(payload["sub"])
    user_service = UserService(db)
    await user_service.reset_password(user_id, data.password)
    
    return {"message": "Password reset successful"}


@router.post("/verify-email")
async def verify_email(
    data: EmailVerificationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify email with token."""
    payload = decode_token(data.token)
    if not payload or not verify_token_type(payload, "email_verification"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token",
        )
    
    user_id = UUID(payload["sub"])
    user_service = UserService(db)
    success = await user_service.verify_email(user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already verified or invalid token",
        )
    
    return {"message": "Email verified successfully"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user profile."""
    user_service = UserService(db)
    user = await user_service.get_by_id(current_user.user_id)
    return user


# Import settings for APP_URL
from app.core.config import get_settings
settings = get_settings()