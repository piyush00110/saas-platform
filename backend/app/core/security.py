"""Security utilities: password hashing, JWT tokens, API keys."""
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from uuid import UUID

from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import SecretStr

from app.core.config import get_settings


settings = get_settings()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=settings.BCRYPT_ROUNDS)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


# JWT Token functions
def create_access_token(
    subject: str | UUID,
    role: str,
    store_id: Optional[UUID] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }
    
    if store_id:
        to_encode["store_id"] = str(store_id)
    
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(
    subject: str | UUID,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT refresh token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
    }
    
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_typed_token(subject: str | UUID, token_type: str, expires_minutes: int = 60) -> str:
    """Create a single-purpose JWT (email verification, password reset, etc.)."""
    now = datetime.now(timezone.utc)
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": token_type,
        "type": token_type,
        "exp": now + timedelta(minutes=expires_minutes),
        "iat": now,
    }
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_email_verification_token(subject: str | UUID) -> str:
    """Create an email verification token (24h expiry)."""
    return create_typed_token(subject, "email_verification", expires_minutes=24 * 60)


def create_password_reset_token(subject: str | UUID) -> str:
    """Create a password reset token (1h expiry)."""
    return create_typed_token(subject, "password_reset", expires_minutes=60)


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except JWTError:
        return None


def verify_token_type(payload: Dict[str, Any], expected_type: str) -> bool:
    """Verify token type matches expected type."""
    return payload.get("type") == expected_type


# Token payload models
class TokenPayload:
    """Decoded token payload."""
    def __init__(self, payload: Dict[str, Any]):
        self.sub: str = payload.get("sub", "")
        self.role: str = payload.get("role", "")
        self.store_id: Optional[str] = payload.get("store_id")
        self.exp: int = payload.get("exp", 0)
        self.type: str = payload.get("type", "")
    
    @property
    def user_id(self) -> UUID:
        return UUID(self.sub)
    
    @property
    def store_uuid(self) -> Optional[UUID]:
        if self.store_id:
            return UUID(self.store_id)
        return None
    
    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc).timestamp() > self.exp
    
    @property
    def is_super_admin(self) -> bool:
        return self.role == "super_admin"
    
    @property
    def is_store_admin(self) -> bool:
        return self.role == "store_admin"


# API Key generation (for webhook signatures, etc.)
import secrets
import hashlib
import hmac


def generate_api_key(prefix: str = "sk") -> str:
    """Generate a secure API key."""
    return f"{prefix}_{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage."""
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(plain_key: str, hashed_key: str) -> bool:
    """Verify an API key against its hash."""
    return hmac.compare_digest(hash_api_key(plain_key), hashed_key)


# Razorpay signature verification
def verify_razorpay_signature(
    payload: bytes,
    signature: str,
    secret: str,
) -> bool:
    """Verify Razorpay webhook signature."""
    expected_signature = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected_signature, signature)


# Secure random string generation
def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def generate_order_number(store_prefix: str) -> str:
    """Generate a human-readable order number."""
    from datetime import datetime
    timestamp = datetime.now().strftime("%y%m%d%H%M%S")
    random_part = secrets.token_hex(3).upper()
    return f"{store_prefix.upper()}-{timestamp}-{random_part}"


# Rate limiting key generators
def get_rate_limit_key(identifier: str, endpoint: str) -> str:
    """Generate a rate limit key."""
    return f"ratelimit:{endpoint}:{identifier}"


# CSRF token (for forms)
def generate_csrf_token() -> str:
    """Generate a CSRF token."""
    return secrets.token_urlsafe(32)


def verify_csrf_token(token: str, expected: str) -> bool:
    """Verify a CSRF token."""
    return hmac.compare_digest(token, expected)