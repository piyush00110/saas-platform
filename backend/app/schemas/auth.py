"""Auth schemas."""
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, field_validator


class UserRegister(BaseModel):
    """User registration request."""
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., min_length=8, max_length=128, description="Password")
    name: str = Field(..., min_length=2, max_length=100, description="Full name")
    phone: Optional[str] = Field(default=None, pattern=r"^\+?[1-9]\d{1,14}$", description="Phone number")
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        # Check for at least one uppercase, lowercase, digit, special char
        import re
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError("Password must contain at least one special character")
        return v


class UserLogin(BaseModel):
    """User login request."""
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., description="Password")
    remember_me: bool = Field(default=False, description="Extend token expiry")


class TokenResponse(BaseModel):
    """Token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: "UserResponse"


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""
    refresh_token: str = Field(..., description="Refresh token")


class PasswordResetRequest(BaseModel):
    """Password reset request."""
    email: EmailStr = Field(..., description="User email")


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation."""
    token: str = Field(..., description="Reset token from email")
    password: str = Field(..., min_length=8, max_length=128, description="New password")
    password_confirm: str = Field(..., description="Confirm new password")
    
    @field_validator("password_confirm")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if info.data.get("password") != v:
            raise ValueError("Passwords do not match")
        return v


class EmailVerificationRequest(BaseModel):
    """Email verification request."""
    token: str = Field(..., description="Verification token from email")


# Forward reference
from app.schemas.user import UserResponse
TokenResponse.model_rebuild()