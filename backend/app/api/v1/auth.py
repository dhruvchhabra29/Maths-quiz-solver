"""
ThemeMath Backend - Authentication API Routes
"""
from datetime import timedelta, timezone, datetime
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token,
    revoke_token,
)
from app.core.permissions import CurrentUser, Role, get_current_user
from app.models import User, UserRole
from app.schemas import (
    LoginRequest,
    LoginResponse,
    Token,
    TokenPayload,
    RefreshTokenRequest,
    ChangePasswordRequest,
    UserResponse,
    UserCreate,
    UserUpdate,
    ErrorResponse,
)

router = APIRouter()
settings = get_settings()


@router.post("/login", response_model=LoginResponse, summary="User login")
async def login(
    response: Response,
    credentials: LoginRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate user and return access/refresh tokens."""
    client_ip = http_request.client.host if http_request.client else "unknown"

    # Find user by email
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Check account lockout
    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is locked until {user.locked_until.isoformat()}",
        )

    if not verify_password(credentials.password, user.hashed_password):
        # Increment failed login attempts
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    # Reset failed login attempts on successful login
    user.failed_login_attempts = 0
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()

    # Create tokens
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "name": user.full_name,
            "role": user.role.value,
        }
    )
    refresh_token = create_refresh_token(
        data={"sub": str(user.id), "email": user.email}
    )

    # Set secure cookies
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=access_token,
        httponly=settings.SESSION_COOKIE_HTTPONLY,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        max_age=settings.SESSION_EXPIRE_MINUTES * 60,
    )

    return LoginResponse(
        user=UserResponse.model_validate(user),
        tokens=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.SESSION_EXPIRE_MINUTES * 60,
        ),
    )


@router.post("/refresh", response_model=Token, summary="Refresh access token")
async def refresh_token(request: RefreshTokenRequest):
    """Refresh access token using refresh token."""
    payload = verify_token(request.refresh_token, token_type="refresh")
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    access_token = create_access_token(
        data={
            "sub": payload["sub"],
            "email": payload["email"],
            "name": payload.get("name", ""),
            "role": payload.get("role", "student"),
        }
    )
    new_refresh_token = create_refresh_token(
        data={"sub": payload["sub"], "email": payload["email"]}
    )

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.SESSION_EXPIRE_MINUTES * 60,
    )


@router.post("/logout", summary="User logout")
async def logout(
    response: Response,
    http_request: Request,
):
    """Logout user by clearing cookies and revoking the token."""
    # Revoke the current access token if available
    token = http_request.cookies.get(settings.SESSION_COOKIE_NAME)
    if token:
        revoke_token(token)

    response.delete_cookie(key=settings.SESSION_COOKIE_NAME)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse, summary="Get current user")
async def get_me(current_user: CurrentUser = Depends(get_current_user)):
    """Get current authenticated user info."""
    # In production, fetch from DB
    return UserResponse(
        id=UUID(current_user.id),
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        is_active=current_user.is_active,
        is_verified=True,  # TODO: fetch from DB
        created_at=current_user.created_at if hasattr(current_user, 'created_at') else None,
        updated_at=current_user.updated_at if hasattr(current_user, 'updated_at') else None,
        last_login_at=None,
    )


@router.post("/change-password", summary="Change password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change user password."""
    result = await db.execute(select(User).where(User.id == UUID(current_user.id)))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(request.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    user.hashed_password = hash_password(request.new_password)
    await db.commit()

    return {"message": "Password changed successfully"}


# Admin-only user management
@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="Create user (admin)")
async def create_user(
    user_data: UserCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new user (admin only)."""
    if not current_user.has_permission("manage_admins"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    # Check if email exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        full_name=user_data.full_name,
        role=user_data.role,
        is_active=user_data.is_active,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return UserResponse.model_validate(user)


@router.get("/users", response_model=list[UserResponse], summary="List users (admin)")
async def list_users(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all users (admin only)."""
    if not current_user.has_permission("manage_admins"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()

    return [UserResponse.model_validate(u) for u in users]


@router.patch("/users/{user_id}", response_model=UserResponse, summary="Update user (admin)")
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update user (admin only)."""
    if not current_user.has_permission("manage_admins"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    await db.commit()
    await db.refresh(user)

    return UserResponse.model_validate(user)