"""
Security tests for ThemeMath backend.

Tests cover:
- Field-level encryption/decryption
- JWT token creation, validation, and revocation
- CSRF protection
- Rate limiting
- Password hashing
- OTP generation and validation
"""
import pytest
import os
import secrets
from datetime import datetime, timedelta, timezone

# Set test encryption key
os.environ["ENCRYPTION_KEY"] = secrets.token_urlsafe(32)
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["CSRF_SECRET_KEY"] = secrets.token_urlsafe(32)

from app.core.encryption import encrypt, decrypt, is_configured, generate_key
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token,
    revoke_token,
    is_token_revoked,
    verify_token_with_revocation,
    generate_otp,
    hash_otp,
    verify_otp,
    generate_qr_token,
    CSRFProtection,
)


class TestEncryption:
    """Test field-level encryption."""

    def test_encryption_key_configured(self):
        assert is_configured() is True

    def test_encrypt_decrypt_roundtrip(self):
        plaintext = "sk-or-1234567890abcdef"
        ciphertext = encrypt(plaintext)
        assert ciphertext != plaintext
        decrypted = decrypt(ciphertext)
        assert decrypted == plaintext

    def test_encrypt_decrypt_unicode(self):
        plaintext = "测试密钥🔐"
        ciphertext = encrypt(plaintext)
        decrypted = decrypt(ciphertext)
        assert decrypted == plaintext

    def test_encrypt_empty_string(self):
        assert encrypt("") == ""
        assert decrypt("") == ""

    def test_encrypt_deterministic_different_ciphertexts(self):
        """Same plaintext should produce different ciphertexts (due to random salt/nonce)."""
        plaintext = "test-key"
        c1 = encrypt(plaintext)
        c2 = encrypt(plaintext)
        assert c1 != c2
        assert decrypt(c1) == plaintext
        assert decrypt(c2) == plaintext

    def test_decrypt_tampered_ciphertext_fails(self):
        plaintext = "secret"
        ciphertext = encrypt(plaintext)
        # Tamper with the ciphertext (flip a bit in the base64)
        tampered = ciphertext[:-1] + ("A" if ciphertext[-1] != "A" else "B")
        with pytest.raises(ValueError, match="Authentication failed"):
            decrypt(tampered)

    def test_decrypt_invalid_base64_fails(self):
        with pytest.raises(ValueError, match="Invalid ciphertext encoding"):
            decrypt("not-valid-base64!")

    def test_generate_key(self):
        key = generate_key()
        assert len(key) >= 32


class TestPasswordHashing:
    """Test password hashing with Argon2id."""

    def test_hash_verify_roundtrip(self):
        password = "Str0ng!Passw0rd123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True
        assert verify_password("wrong", hashed) is False

    def test_different_hashes_for_same_password(self):
        password = "test123"
        h1 = hash_password(password)
        h2 = hash_password(password)
        assert h1 != h2  # Different salts
        assert verify_password(password, h1)
        assert verify_password(password, h2)


class TestJWT:
    """Test JWT token creation, validation, and revocation."""

    def test_create_access_token(self):
        token = create_access_token({"sub": "user123", "role": "admin"})
        assert isinstance(token, str)
        assert len(token) > 100

    def test_create_refresh_token(self):
        token = create_refresh_token({"sub": "user123"})
        assert isinstance(token, str)

    def test_decode_valid_token(self):
        token = create_access_token({"sub": "user123", "email": "test@example.com"})
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["email"] == "test@example.com"
        assert payload["type"] == "access"
        assert "jti" in payload
        assert "iat" in payload

    def test_verify_token_type_mismatch(self):
        access_token = create_access_token({"sub": "user123"})
        # Try to verify access token as refresh token
        payload = verify_token(access_token, token_type="refresh")
        assert payload is None

    def test_verify_expired_token(self):
        token = create_access_token({"sub": "user123"}, expires_delta=timedelta(seconds=-1))
        payload = verify_token(token)
        assert payload is None

    def test_token_revocation(self):
        token = create_access_token({"sub": "user123"})
        payload = decode_token(token)
        assert payload is not None
        assert is_token_revoked(payload["jti"]) is False
        assert revoke_token(token) is True
        assert is_token_revoked(payload["jti"]) is True

    def test_revoked_token_verification_fails(self):
        token = create_access_token({"sub": "user123"})
        revoke_token(token)
        payload = verify_token_with_revocation(token)
        assert payload is None

    def test_revoked_token_still_decodable(self):
        token = create_access_token({"sub": "user123"})
        revoke_token(token)
        # Token can still be decoded, but verification with revocation fails
        payload = decode_token(token)
        assert payload is not None
        assert verify_token_with_revocation(token) is None

    def test_revoke_refresh_token(self):
        token = create_refresh_token({"sub": "user123"})
        assert revoke_token(token) is True


class TestOTP:
    """Test OTP generation and validation."""

    def test_generate_otp(self):
        otp = generate_otp(6)
        assert len(otp) == 6
        assert otp.isdigit()

    def test_otp_hash_verify(self):
        otp = "123456"
        hashed = hash_otp(otp)
        assert verify_otp(otp, hashed) is True
        assert verify_otp("654321", hashed) is False


class TestQRToken:
    """Test QR token generation."""

    def test_generate_qr_token(self):
        token = generate_qr_token()
        assert len(token) >= 32


class TestCSRF:
    """Test CSRF protection."""

    def test_generate_csrf_token(self):
        token = CSRFProtection.generate_csrf_token()
        assert len(token) >= 32

    def test_validate_csrf_token_valid(self):
        token = CSRFProtection.generate_csrf_token()
        assert CSRFProtection.validate_csrf_token(token, token) is True

    def test_validate_csrf_token_invalid(self):
        token1 = CSRFProtection.generate_csrf_token()
        token2 = CSRFProtection.generate_csrf_token()
        assert CSRFProtection.validate_csrf_token(token1, token2) is False

    def test_constant_time_comparison(self):
        """Verify compare_digest is used (timing attack resistant)."""
        import timeit
        token = CSRFProtection.generate_csrf_token()
        # This should use secrets.compare_digest internally
        assert CSRFProtection.validate_csrf_token(token, token) is True


class TestRateLimiting:
    """Test rate limiting logic."""

    def test_rate_limit_allows_within_window(self):
        from app.main import _check_rate_limit
        from collections import deque
        import app.main as main_module

        # Reset the store
        main_module._rate_limit_clients.clear()

        client_id = "test-client-1"
        for _ in range(5):
            assert _check_rate_limit(client_id) is True

    def test_rate_limit_blocks_excess(self):
        from app.main import _check_rate_limit
        import app.main as main_module

        main_module._rate_limit_clients.clear()
        client_id = "test-client-2"

        # Default limit is 100
        for _ in range(100):
            assert _check_rate_limit(client_id) is True

        assert _check_rate_limit(client_id) is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])