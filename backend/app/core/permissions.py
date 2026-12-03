"""
ThemeMath Backend - Permissions & Role-Based Access Control
"""
from datetime import datetime
from enum import Enum
from typing import Set, List, Optional
from dataclasses import dataclass, field
from functools import wraps
from uuid import UUID

from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_token
from app.core.config import get_settings
from app.core.database import get_db


settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)


class Role(str, Enum):
    """System roles."""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class Permission(str, Enum):
    """Granular permissions."""
    # System
    MANAGE_ADMINS = "manage_admins"
    MANAGE_SYSTEM_SETTINGS = "manage_system_settings"
    MANAGE_AI_PROVIDERS = "manage_ai_providers"
    MANAGE_EMAIL_SETTINGS = "manage_email_settings"
    MANAGE_INSTITUTION_SETTINGS = "manage_institution_settings"
    VIEW_AUDIT_LOGS = "view_audit_logs"
    MANAGE_SECURITY_SETTINGS = "manage_security_settings"

    # Campaigns
    CREATE_CAMPAIGN = "create_campaign"
    EDIT_CAMPAIGN = "edit_campaign"
    DELETE_CAMPAIGN = "delete_campaign"
    VIEW_CAMPAIGN = "view_campaign"
    PUBLISH_CAMPAIGN = "publish_campaign"
    CLOSE_CAMPAIGN = "close_campaign"
    ARCHIVE_CAMPAIGN = "archive_campaign"
    DUPLICATE_CAMPAIGN = "duplicate_campaign"

    # Questions
    GENERATE_QUESTIONS = "generate_questions"
    EDIT_QUESTIONS = "edit_questions"
    APPROVE_QUESTIONS = "approve_questions"
    DELETE_QUESTIONS = "delete_questions"
    VIEW_QUESTION_BANK = "view_question_bank"

    # Posters
    CREATE_POSTERS = "create_posters"
    EDIT_POSTERS = "edit_posters"
    EXPORT_POSTERS = "export_posters"
    VIEW_POSTER_STUDIO = "view_poster_studio"

    # QR Codes
    GENERATE_QR = "generate_qr"
    REGENERATE_QR = "regenerate_qr"
    REVOKE_QR = "revoke_qr"
    VIEW_QR_MANAGEMENT = "view_qr_management"

    # Submissions
    VIEW_SUBMISSIONS = "view_submissions"
    EXPORT_SUBMISSIONS = "export_submissions"
    VIEW_LEADERBOARD = "view_leaderboard"

    # Analytics
    VIEW_ANALYTICS = "view_analytics"
    EXPORT_ANALYTICS = "export_analytics"

    # Student
    ACCESS_CAMPAIGN = "access_campaign"
    SUBMIT_ANSWERS = "submit_answers"
    VIEW_OWN_SUBMISSION = "view_own_submission"
    VIEW_OWN_RESULTS = "view_own_results"


# Role-Permission Mapping
ROLE_PERMISSIONS: dict[Role, Set[Permission]] = {
    Role.SUPER_ADMIN: {
        Permission.MANAGE_ADMINS,
        Permission.MANAGE_SYSTEM_SETTINGS,
        Permission.MANAGE_AI_PROVIDERS,
        Permission.MANAGE_EMAIL_SETTINGS,
        Permission.MANAGE_INSTITUTION_SETTINGS,
        Permission.VIEW_AUDIT_LOGS,
        Permission.MANAGE_SECURITY_SETTINGS,
        Permission.CREATE_CAMPAIGN,
        Permission.EDIT_CAMPAIGN,
        Permission.DELETE_CAMPAIGN,
        Permission.VIEW_CAMPAIGN,
        Permission.PUBLISH_CAMPAIGN,
        Permission.CLOSE_CAMPAIGN,
        Permission.ARCHIVE_CAMPAIGN,
        Permission.DUPLICATE_CAMPAIGN,
        Permission.GENERATE_QUESTIONS,
        Permission.EDIT_QUESTIONS,
        Permission.APPROVE_QUESTIONS,
        Permission.DELETE_QUESTIONS,
        Permission.VIEW_QUESTION_BANK,
        Permission.CREATE_POSTERS,
        Permission.EDIT_POSTERS,
        Permission.EXPORT_POSTERS,
        Permission.VIEW_POSTER_STUDIO,
        Permission.GENERATE_QR,
        Permission.REGENERATE_QR,
        Permission.REVOKE_QR,
        Permission.VIEW_QR_MANAGEMENT,
        Permission.VIEW_SUBMISSIONS,
        Permission.EXPORT_SUBMISSIONS,
        Permission.VIEW_LEADERBOARD,
        Permission.VIEW_ANALYTICS,
        Permission.EXPORT_ANALYTICS,
    },
    Role.ADMIN: {
        Permission.CREATE_CAMPAIGN,
        Permission.EDIT_CAMPAIGN,
        Permission.VIEW_CAMPAIGN,
        Permission.PUBLISH_CAMPAIGN,
        Permission.CLOSE_CAMPAIGN,
        Permission.ARCHIVE_CAMPAIGN,
        Permission.DUPLICATE_CAMPAIGN,
        Permission.GENERATE_QUESTIONS,
        Permission.EDIT_QUESTIONS,
        Permission.APPROVE_QUESTIONS,
        Permission.DELETE_QUESTIONS,
        Permission.VIEW_QUESTION_BANK,
        Permission.CREATE_POSTERS,
        Permission.EDIT_POSTERS,
        Permission.EXPORT_POSTERS,
        Permission.VIEW_POSTER_STUDIO,
        Permission.GENERATE_QR,
        Permission.REGENERATE_QR,
        Permission.REVOKE_QR,
        Permission.VIEW_QR_MANAGEMENT,
        Permission.VIEW_SUBMISSIONS,
        Permission.EXPORT_SUBMISSIONS,
        Permission.VIEW_LEADERBOARD,
        Permission.VIEW_ANALYTICS,
        Permission.EXPORT_ANALYTICS,
    },
    Role.TEACHER: {
        Permission.CREATE_CAMPAIGN,
        Permission.EDIT_CAMPAIGN,
        Permission.VIEW_CAMPAIGN,
        Permission.PUBLISH_CAMPAIGN,
        Permission.CLOSE_CAMPAIGN,
        Permission.ARCHIVE_CAMPAIGN,
        Permission.DUPLICATE_CAMPAIGN,
        Permission.GENERATE_QUESTIONS,
        Permission.EDIT_QUESTIONS,
        Permission.APPROVE_QUESTIONS,
        Permission.DELETE_QUESTIONS,
        Permission.VIEW_QUESTION_BANK,
        Permission.CREATE_POSTERS,
        Permission.EDIT_POSTERS,
        Permission.EXPORT_POSTERS,
        Permission.VIEW_POSTER_STUDIO,
        Permission.GENERATE_QR,
        Permission.REGENERATE_QR,
        Permission.VIEW_QR_MANAGEMENT,
        Permission.VIEW_SUBMISSIONS,
        Permission.EXPORT_SUBMISSIONS,
        Permission.VIEW_LEADERBOARD,
        Permission.VIEW_ANALYTICS,
        Permission.EXPORT_ANALYTICS,
    },
    Role.STUDENT: {
        Permission.ACCESS_CAMPAIGN,
        Permission.SUBMIT_ANSWERS,
        Permission.VIEW_OWN_SUBMISSION,
        Permission.VIEW_OWN_RESULTS,
    },
}


def get_permissions_for_role(role: Role) -> Set[Permission]:
    """Get all permissions for a role."""
    return ROLE_PERMISSIONS.get(role, set())


def role_has_permission(role: Role, permission: Permission) -> bool:
    """Check if a role has a specific permission."""
    return permission in get_permissions_for_role(role)


@dataclass
class CurrentUser:
    """Current authenticated user."""
    id: str
    email: str
    full_name: str
    role: Role
    is_active: bool = True
    is_verified: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    permissions: Set[Permission] = field(default_factory=set)

    def __post_init__(self):
        if not self.permissions:
            self.permissions = get_permissions_for_role(self.role)

    def has_permission(self, permission: Permission) -> bool:
        return permission in self.permissions

    def has_any_permission(self, permissions: List[Permission]) -> bool:
        return any(p in self.permissions for p in permissions)

    def has_all_permissions(self, permissions: List[Permission]) -> bool:
        return all(p in self.permissions for p in permissions)


# Permission dependency factory
def require_permission(permission: Permission):
    """FastAPI dependency to require a specific permission."""
    async def permission_checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not current_user.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission.value} required",
            )
        return current_user
    return permission_checker


def require_any_permission(permissions: List[Permission]):
    """FastAPI dependency to require any of the given permissions."""
    async def permission_checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not current_user.has_any_permission(permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: one of {[p.value for p in permissions]} required",
            )
        return current_user
    return permission_checker


def require_role(*roles: Role):
    """FastAPI dependency to require a specific role."""
    async def role_checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role required: {[r.value for r in roles]}",
            )
        return current_user
    return role_checker


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    """Authenticate current user from Bearer header or HttpOnly session cookie."""
    from app.models import User

    token: Optional[str] = None
    if credentials and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    if not token:
        token = request.cookies.get(settings.SESSION_COOKIE_NAME)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_token(token, token_type="access")
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = UUID(str(payload["sub"]))
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    try:
        role = Role(user.role.value)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid user role",
        )

    return CurrentUser(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=role,
        is_active=user.is_active,
        is_verified=user.is_verified,
        created_at=user.created_at,
        updated_at=user.updated_at,
        last_login_at=user.last_login_at,
    )


STUDENT_SESSION_COOKIE_NAME = "thememath_student_session"


async def get_verified_student_token_payload(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> dict:
    """Extract and verify a student session JWT from header or cookie."""
    token: Optional[str] = None
    if credentials and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    if not token:
        token = request.headers.get("X-Student-Token")
    if not token:
        token = request.cookies.get(STUDENT_SESSION_COOKIE_NAME)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Student verification session required. Please verify OTP first.",
        )

    payload = verify_token(token, token_type="student_session")
    if not payload or not payload.get("sub") or not payload.get("email"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired student verification session",
        )
    return payload