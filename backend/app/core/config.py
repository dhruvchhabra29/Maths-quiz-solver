"""
ThemeMath Backend - Core Configuration
"""
from functools import lru_cache
from typing import List, Optional
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # =========================================================================
    # APPLICATION SETTINGS
    # =========================================================================
    APP_NAME: str = "ThemeMath"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = Field(..., min_length=32)
    API_V1_PREFIX: str = "/api/v1"

    # =========================================================================
    # DATABASE SETTINGS
    # =========================================================================
    DATABASE_URL: str = Field(..., description="PostgreSQL connection URL")
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30

    # =========================================================================
    # AI PROVIDER SETTINGS
    # =========================================================================
    # OpenRouter (Primary)
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "solar-mini4:free"
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_TIMEOUT: int = 60
    OPENROUTER_MAX_RETRIES: int = 3

    # Anthropic Claude (Fallback)
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"
    ANTHROPIC_BASE_URL: str = "https://api.anthropic.com"
    ANTHROPIC_TIMEOUT: int = 60
    ANTHROPIC_MAX_RETRIES: int = 3

    # AI Configuration
    AI_PRIMARY_PROVIDER: str = "openrouter"
    AI_FALLBACK_PROVIDER: str = "anthropic"
    AI_ENABLE_FALLBACK: bool = True
    AI_REQUEST_TIMEOUT: int = 120
    AI_MAX_TOKENS: int = 4096
    AI_TEMPERATURE: float = 0.7

    # =========================================================================
    # EMAIL SETTINGS
    # =========================================================================
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    EMAIL_FROM: str = ""
    EMAIL_FROM_NAME: str = "ThemeMath"

    # OTP Settings
    OTP_LENGTH: int = 6
    OTP_EXPIRY_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 3
    OTP_RESEND_COOLDOWN_SECONDS: int = 60
    EMAIL_VERIFICATION_DOMAIN_ALLOWLIST: str = "university.edu.in"

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug_setting(cls, value):
        """Accept common environment labels as well as boolean values."""
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "production", "prod", "false", "0", "no", "off"}:
                return False
            if normalized in {"debug", "development", "dev", "true", "1", "yes", "on"}:
                return True
        return value

    @field_validator("EMAIL_VERIFICATION_DOMAIN_ALLOWLIST")
    @classmethod
    def parse_domain_allowlist(cls, v: str) -> List[str]:
        return [d.strip().lower() for d in v.split(",") if d.strip()]

    # =========================================================================
    # SECURITY SETTINGS
    # =========================================================================
    PASSWORD_HASH_ALGORITHM: str = "argon2id"
    PASSWORD_HASH_MEMORY_COST: int = 65536
    PASSWORD_HASH_TIME_COST: int = 3
    PASSWORD_HASH_PARALLELISM: int = 4

    SESSION_COOKIE_NAME: str = "thememath_session"
    SESSION_COOKIE_SECURE: bool = False
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "lax"
    SESSION_EXPIRE_MINUTES: int = 60

    CSRF_SECRET_KEY: str = ""

    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    CORS_ALLOW_CREDENTIALS: bool = True

    @field_validator("CORS_ORIGINS")
    @classmethod
    def parse_cors_origins(cls, v: str) -> List[str]:
        return [o.strip() for o in v.split(",") if o.strip()]

    # =========================================================================
    # QR CODE SETTINGS
    # =========================================================================
    QR_CODE_BASE_URL: str = "http://localhost:3000/submit"
    QR_TOKEN_LENGTH: int = 32
    QR_CODE_SIZE: int = 300
    QR_CODE_BORDER: int = 4
    QR_CODE_ERROR_CORRECTION: str = "M"

    # =========================================================================
    # POSTER SETTINGS
    # =========================================================================
    POSTER_OUTPUT_DIR: str = "./posters"
    POSTER_QR_DIR: str = "./qr_codes"
    LATEX_COMPILER: str = "pdflatex"
    LATEX_COMPILE_TIMEOUT: int = 60
    LATEX_TEMPLATE_DIR: str = "./backend/templates/latex"

    # =========================================================================
    # FILE UPLOAD SETTINGS
    # =========================================================================
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_UPLOAD_TYPES: str = "image/png,image/jpeg,image/svg+xml,application/pdf"
    UPLOAD_DIR: str = "./uploads"

    # =========================================================================
    # INSTITUTION SETTINGS
    # =========================================================================
    INSTITUTION_NAME: str = "Your University Name"
    INSTITUTION_LOGO_URL: Optional[str] = None
    INSTITUTION_ADDRESS: Optional[str] = None
    INSTITUTION_CONTACT_EMAIL: str = "math-dept@university.edu.in"

    # =========================================================================
    # LOGGING SETTINGS
    # =========================================================================
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_FILE: str = "./logs/thememath.log"

    # =========================================================================
    # MONITORING
    # =========================================================================
    HEALTH_CHECK_ENABLED: bool = True
    METRICS_ENABLED: bool = False

    @property
    def cors_origins_list(self) -> List[str]:
        # CORS_ORIGENS is already parsed to a list by the field validator
        return self.CORS_ORIGINS

    @property
    def allowed_email_domains(self) -> List[str]:
        # EMAIL_VERIFICATION_DOMAIN_ALLOWLIST is already parsed to a list
        # by the field validator
        return self.EMAIL_VERIFICATION_DOMAIN_ALLOWLIST

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        """Enforce safe CORS and production security defaults."""
        if self.CORS_ALLOW_CREDENTIALS and "*" in self.CORS_ORIGINS:
            raise ValueError("CORS_ORIGINS cannot contain '*' when CORS_ALLOW_CREDENTIALS is enabled")
        if self.ENVIRONMENT.lower() == "production":
            if self.DEBUG:
                raise ValueError("DEBUG must be False in production")
            if not self.SESSION_COOKIE_SECURE:
                raise ValueError("SESSION_COOKIE_SECURE must be True in production")
            if "change-in-production" in self.SECRET_KEY:
                raise ValueError("SECRET_KEY must not use the example placeholder in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
