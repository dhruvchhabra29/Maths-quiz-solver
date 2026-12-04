"""
ThemeMath Backend - Main FastAPI Application
"""
from collections import OrderedDict, deque
import ipaddress
import logging
import time
from contextlib import asynccontextmanager
from threading import Lock
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from jose import JWTError

from app.core.config import get_settings
from app.core.database import engine, init_db, close_db
from app.api.v1 import api_router

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting ThemeMath application...")
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down ThemeMath application...")
    await close_db()
    logger.info("Application shutdown complete")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Themed Mathematics Puzzle & Competition Platform",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Student-Token"],
)


# In-memory sliding-window rate limiter state
_rate_limit_lock = Lock()
_rate_limit_buckets: OrderedDict[tuple[str, str], deque[float]] = OrderedDict()
_RATE_LIMIT_MAX_BUCKETS = 10_000
_STRICT_AUTH_PATHS = (
    f"{settings.API_V1_PREFIX}/auth/login",
    f"{settings.API_V1_PREFIX}/auth/refresh",
    f"{settings.API_V1_PREFIX}/student/request-otp",
    f"{settings.API_V1_PREFIX}/student/verify-otp",
)


def _client_ip(request: Request) -> str:
    """Resolve the client IP used for rate limiting.

    Proxy headers are only trusted when the direct peer is loopback (the
    documented deployment uses a same-host reverse proxy). The last
    ``X-Forwarded-For`` entry is used because nginx appends the real peer
    address, preventing clients from spoofing the value by sending their own
    header.
    """
    direct = request.client.host if request.client else "unknown"
    try:
        direct_ip = ipaddress.ip_address(direct)
    except ValueError:
        return direct

    # The deployment proxy runs on the same host. Trusting every private
    # network peer would let any LAN client spoof another address.
    if not direct_ip.is_loopback:
        return direct

    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        candidate = forwarded.split(",")[-1].strip()
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            pass

    real_ip = (request.headers.get("x-real-ip") or "").strip()
    if real_ip:
        try:
            ipaddress.ip_address(real_ip)
            return real_ip
        except ValueError:
            pass

    return direct


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    """Apply sliding-window rate limiting and standard security response headers."""
    if settings.RATE_LIMIT_ENABLED and request.method != "OPTIONS":
        client_ip = _client_ip(request)
        path = request.url.path
        is_strict = path in _STRICT_AUTH_PATHS
        bucket_key = (client_ip, path if is_strict else "global")
        limit = min(10, settings.RATE_LIMIT_REQUESTS) if is_strict else settings.RATE_LIMIT_REQUESTS
        window = settings.RATE_LIMIT_WINDOW_SECONDS
        now = time.monotonic()

        with _rate_limit_lock:
            bucket = _rate_limit_buckets.get(bucket_key)
            if bucket is None:
                # Evict the least recently used client bucket before adding
                # another one, keeping memory bounded under IP churn.
                if len(_rate_limit_buckets) >= _RATE_LIMIT_MAX_BUCKETS:
                    _rate_limit_buckets.popitem(last=False)
                bucket = deque()
                _rate_limit_buckets[bucket_key] = bucket
            else:
                _rate_limit_buckets.move_to_end(bucket_key)
            cutoff = now - window
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Rate limit exceeded. Please try again later.", "error_code": "RATE_LIMIT_EXCEEDED"},
                )
            bucket.append(now)

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith((f"{settings.API_V1_PREFIX}/auth", f"{settings.API_V1_PREFIX}/student")):
        response.headers.setdefault("Cache-Control", "no-store")
    if not settings.DEBUG:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Never echo the submitted value back: Pydantic errors include an "input"
    # field, which would reflect passwords/OTPs/tokens in the response body.
    sanitized_errors = [
        {
            "type": error.get("type"),
            "loc": error.get("loc", ()),
            "msg": error.get("msg", "Invalid value"),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": sanitized_errors, "error_code": "VALIDATION_ERROR"},
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(f"Database error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Database error occurred", "error_code": "DATABASE_ERROR"},
    )


@app.exception_handler(JWTError)
async def jwt_exception_handler(request: Request, exc: JWTError):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": "Invalid authentication token", "error_code": "INVALID_TOKEN"},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error", "error_code": "INTERNAL_ERROR"},
    )


# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# Health check endpoint (outside API prefix for load balancers)
@app.get("/health")
async def health_check():
    """Report readiness only when the database can accept queries."""
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("Health check failed: database unavailable")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "error_code": "DATABASE_UNAVAILABLE"},
        )

    return {
        "status": "ready",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs" if settings.DEBUG else "disabled",
    }
