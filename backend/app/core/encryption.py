"""
ThemeMath Backend - Field-Level Encryption

Encrypts sensitive fields (AI API keys, SMTP passwords) at rest in the database.

Uses the `cryptography` library's Fernet implementation:
- AES-128 in CBC mode with PKCS7 padding
- HMAC-SHA256 for authentication (encrypt-then-MAC)
- Initialization vector per encryption (random IV)
- Key derivation via HKDF from ENCRYPTION_KEY env var

Fernet is a well-maintained, audited authenticated encryption standard.
No custom cryptographic constructions are used.
"""
import base64
import os
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import get_settings

settings = get_settings()

_ENCRYPTION_KEY: Optional[str] = None
_FERNET: Optional[Fernet] = None


def _get_fernet() -> Optional[Fernet]:
    """Resolve and cache a Fernet instance derived from ENCRYPTION_KEY."""
    global _ENCRYPTION_KEY, _FERNET
    if _FERNET is not None:
        return _FERNET

    key = getattr(settings, "ENCRYPTION_KEY", None) or os.environ.get("ENCRYPTION_KEY")
    if not key:
        return None

    _ENCRYPTION_KEY = key

    # Derive a 32-byte key from the user-provided secret using HKDF-SHA256
    derived = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"thememath-encryption",
    ).derive(key.encode("utf-8"))

    _FERNET = Fernet(base64.urlsafe_b64encode(derived))
    return _FERNET


def encrypt(plaintext: str) -> str:
    """
    Encrypt a UTF-8 string and return a base64-encoded Fernet token.

    Raises ValueError if ENCRYPTION_KEY is not configured.
    """
    if not plaintext:
        return plaintext

    fernet = _get_fernet()
    if fernet is None:
        raise ValueError("ENCRYPTION_KEY is not configured; cannot encrypt secrets")

    token = fernet.encrypt(plaintext.encode("utf-8"))
    return token.decode("ascii")


def decrypt(ciphertext_b64: str) -> str:
    """
    Decrypt a base64-encoded Fernet token back to a UTF-8 string.

    Raises ValueError if authentication fails, the token is malformed,
    or ENCRYPTION_KEY is not configured.
    """
    if not ciphertext_b64:
        return ciphertext_b64

    fernet = _get_fernet()
    if fernet is None:
        raise ValueError("ENCRYPTION_KEY is not configured; cannot decrypt secrets")

    # Validate base64url encoding BEFORE calling Fernet, so we can
    # distinguish "invalid encoding" from "valid encoding but tampered HMAC"
    import re
    if not re.match(r'^[A-Za-z0-9\-_]+={0,2}$', ciphertext_b64):
        raise ValueError("Invalid ciphertext encoding") from None

    try:
        plaintext = fernet.decrypt(ciphertext_b64.encode("ascii"))
        return plaintext.decode("utf-8")
    except Exception as exc:
        # Distinguish between invalid base64 encoding and valid base64
        # with invalid HMAC (tampered ciphertext)
        import base64
        try:
            base64.urlsafe_b64decode(ciphertext_b64.encode("ascii") + b"==")
        except Exception:
            raise ValueError("Invalid ciphertext encoding") from None
        raise ValueError(
            "Authentication failed: ciphertext may have been tampered with"
        ) from exc


def is_configured() -> bool:
    """Return True if ENCRYPTION_KEY is configured and Fernet is available."""
    return _get_fernet() is not None


def generate_key() -> str:
    """Generate a new random ENCRYPTION_KEY value."""
    import secrets

    return secrets.token_urlsafe(32)
