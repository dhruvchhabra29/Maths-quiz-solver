"""
ThemeMath Backend - Security Utilities
Password hashing, JWT tokens, and cryptographic utilities.
"""
import base64
import hmac
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet, InvalidToken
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
    to_encode.update({"exp": expire, "type": "access"})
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
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm="HS256"
    )
    return encoded_jwt


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token."""
    if not token or len(token) > 4096:
        return None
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
    if not secrets.compare_digest(str(payload.get("type", "")), token_type):
        return None
    return payload


def create_student_session_token(
    student_id: str,
    email: str,
    campaign_id: Optional[str] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a scoped, signed JWT token for an OTP-verified student."""
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(hours=4))
    payload: Dict[str, Any] = {
        "sub": str(student_id),
        "email": email.lower().strip(),
        "type": "student_session",
        "exp": expire,
    }
    if campaign_id:
        payload["campaign_id"] = str(campaign_id)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)


def generate_otp(length: int = 6) -> str:
    """Generate a numeric OTP."""
    return "".join(str(secrets.randbelow(10)) for _ in range(length))


def hash_otp(otp: str) -> str:
    """Hash an OTP using HMAC-SHA256 keyed with SECRET_KEY."""
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        otp.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_otp(otp: str, otp_hash: str) -> bool:
    """Verify an OTP against its HMAC hash using constant-time comparison."""
    expected = hash_otp(otp)
    return secrets.compare_digest(expected, otp_hash)


def _get_fernet() -> Fernet:
    """Derive a Fernet key from SECRET_KEY for encrypting stored secrets."""
    digest = hashlib.sha256(f"thememath-secret-box:{settings.SECRET_KEY}".encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a secret value for database storage."""
    if not plaintext:
        return ""
    if plaintext.startswith("enc:"):
        return plaintext
    token = _get_fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")
    return f"enc:{token}"


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a secret value from database storage."""
    if not ciphertext:
        return ""
    if not ciphertext.startswith("enc:"):
        return ciphertext
    try:
        return _get_fernet().decrypt(ciphertext[4:].encode("ascii")).decode("utf-8")
    except InvalidToken:
        return ""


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