"""
ThemeMath Backend - Security Utilities
Password hashing, JWT tokens, token revocation, and cryptographic utilities.
"""
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Set
from passlib.context import CryptContext
from jose import jwt, JWTError
from pydantic import SecretStr

from app.core.config import get_settings


settings = get_settings()

# Password hashing context using Argon2id
pwd_context = CryptContext(
    schemes=["argon2"],
    default="argon2",
    argon2__memory_cost=settings.PASSWORD_HASH_MEMORY_COST,
    argon2__time_cost=settings.PASSWORD_HASH_TIME_COST,
    argon2__parallelism=settings.PASSWORD_HASH_PARALLELISM,
    argon2__hash_len=32,
    argon2__salt_size=16,
)


def hash_password(password: str) -> str:
    """Hash a password using Argon2id."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.SESSION_EXPIRE_MINUTES
        )
    jti = secrets.token_urlsafe(16)
    to_encode.update({
        "exp": expire,
        "type": "access",
        "jti": jti,
        "iat": datetime.now(timezone.utc),
    })
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm="HS256"
    )
    return encoded_jwt


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT refresh token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=7)
    jti = secrets.token_urlsafe(16)
    to_encode.update({
        "exp": expire,
        "type": "refresh",
        "jti": jti,
        "iat": datetime.now(timezone.utc),
    })
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm="HS256"
    )
    return encoded_jwt


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        return None


def verify_token(token: str, token_type: str = "access") -> Optional[Dict[str, Any]]:
    """Verify a token and check its type."""
    payload = decode_token(token)
    if not payload:
        return None
    if payload.get("type") != token_type:
        return None
    return payload


# Token revocation using Redis (with in-memory fallback)
try:
    import redis
    _REDIS_CLIENT = redis.from_url(
        getattr(settings, "REDIS_URL", "redis://127.0.0.1:6379/0"),
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )
    _REDIS_AVAILABLE = True
except Exception:
    _REDIS_CLIENT = None
    _REDIS_AVAILABLE = False

# In-memory fallback blocklist (used when Redis is unavailable)
# Format: {jti: expiry_datetime}
_TOKEN_BLOCKLIST: Dict[str, datetime] = {}


def _redis_key(jti: str) -> str:
    return f"token_blocklist:{jti}"


def is_token_revoked(jti: str) -> bool:
    """Check if a token JTI is in the blocklist (Redis or in-memory)."""
    if _REDIS_AVAILABLE and _REDIS_CLIENT:
        try:
            # Redis stores expiry as TTL; if key exists, it's revoked
            return _REDIS_CLIENT.exists(_redis_key(jti)) == 1
        except Exception:
            pass  # Fall back to in-memory

    if jti not in _TOKEN_BLOCKLIST:
        return False
    expiry = _TOKEN_BLOCKLIST[jti]
    if datetime.now(timezone.utc) > expiry:
        del _TOKEN_BLOCKLIST[jti]
        return False
    return True


def revoke_token(token: str) -> bool:
    """Revoke a JWT token by adding its JTI to the blocklist."""
    payload = decode_token(token)
    if not payload:
        return False
    jti = payload.get("jti")
    exp = payload.get("exp")
    if not jti:
        return False
    expiry = datetime.fromtimestamp(exp, tz=timezone.utc) if exp else datetime.now(timezone.utc) + timedelta(days=7)
    ttl = int((expiry - datetime.now(timezone.utc)).total_seconds())
    if ttl <= 0:
        return False

    if _REDIS_AVAILABLE and _REDIS_CLIENT:
        try:
            _REDIS_CLIENT.setex(_redis_key(jti), ttl, "1")
            return True
        except Exception:
            pass  # Fall back to in-memory

    _TOKEN_BLOCKLIST[jti] = expiry
    return True


def verify_token_with_revocation(
    token: str, token_type: str = "access"
) -> Optional[Dict[str, Any]]:
    """Verify a token and check if it has been revoked."""
    payload = verify_token(token, token_type)
    if not payload:
        return None
    jti = payload.get("jti")
    if jti and is_token_revoked(jti):
        return None
    return payload


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def generate_otp(length: int = 6) -> str:
    """Generate a numeric OTP."""
    return "".join(str(secrets.randbelow(10)) for _ in range(length))


def hash_otp(otp: str) -> str:
    """Hash an OTP for storage (SHA-256)."""
    return hashlib.sha256(otp.encode()).hexdigest()


def verify_otp(otp: str, otp_hash: str) -> bool:
    """Verify an OTP against its hash."""
    return hash_otp(otp) == otp_hash


def generate_qr_token() -> str:
    """Generate a unique QR campaign token."""
    return generate_secure_token(settings.QR_TOKEN_LENGTH)


class CSRFProtection:
    """CSRF token generation and validation."""

    @staticmethod
    def generate_csrf_token() -> str:
        """Generate a CSRF token."""
        return secrets.token_urlsafe(32)

    @staticmethod
    def validate_csrf_token(token: str, stored_token: str) -> bool:
        """Validate a CSRF token using constant-time comparison."""
        return secrets.compare_digest(token, stored_token)


def mask_secret(secret: str, visible_chars: int = 4) -> str:
    """Mask a secret for logging/display."""
    if len(secret) <= visible_chars * 2:
        return "*" * len(secret)
    return secret[:visible_chars] + "*" * (len(secret) - visible_chars * 2) + secret[-visible_chars:]


def mask_email(email: str) -> str:
    """Mask an email address for privacy."""
    parts = email.split("@")
    if len(parts) != 2:
        return "***"
    local, domain = parts
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}"