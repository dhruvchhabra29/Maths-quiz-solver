"""
ThemeMath Backend - Permissions & Role-Based Access Control
"""
from enum import Enum
from typing import Set, List, Optional
from dataclasses import dataclass, field
from functools import wraps

from fastapi import HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_token_with_revocation
from app.core.config import get_settings


settings = get_settings()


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
    VIEW_CAMPAIGN_VERSIONS = "view_campaign_versions"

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
    MANUAL_GRADE = "manual_grade"

    # Analytics
    VIEW_ANALYTICS = "view_analytics"
    EXPORT_ANALYTICS = "export_analytics"

    # Student
    ACCESS_CAMPAIGN = "access_campaign"
    SUBMIT_ANSWERS = "submit_answers"
    VIEW_OWN_SUBMISSION = "view_own_submission"
    VIEW_OWN_RESULTS = "view_own_results"
    MANAGE_STUDENT_SESSION = "manage_student_session"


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
        Permission.VIEW_CAMPAIGN_VERSIONS,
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
        Permission.MANUAL_GRADE,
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
        Permission.VIEW_CAMPAIGN_VERSIONS,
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
        Permission.MANUAL_GRADE,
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
        Permission.VIEW_CAMPAIGN_VERSIONS,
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
        Permission.MANUAL_GRADE,
        Permission.VIEW_ANALYTICS,
        Permission.EXPORT_ANALYTICS,
    },
    Role.STUDENT: {
        Permission.ACCESS_CAMPAIGN,
        Permission.SUBMIT_ANSWERS,
        Permission.VIEW_OWN_SUBMISSION,
        Permission.VIEW_OWN_RESULTS,
        Permission.MANAGE_STUDENT_SESSION,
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


# Placeholder for actual user retrieval from token
async def get_current_user(token: str) -> CurrentUser:
    """Get current user from JWT token. To be implemented with actual DB lookup."""
    payload = verify_token_with_revocation(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    # TODO: Fetch user from database using payload["sub"]
    # For now, return a mock user for development
    return CurrentUser(
        id=payload.get("sub", "unknown"),
        email=payload.get("email", "unknown@example.com"),
        full_name=payload.get("name", "Unknown User"),
        role=Role(payload.get("role", "student")),
    )