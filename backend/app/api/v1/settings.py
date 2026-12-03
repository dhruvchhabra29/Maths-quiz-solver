"""
ThemeMath Backend - System Settings API Routes
"""
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.core.security import mask_secret
from app.models import SystemSetting, User, UserRole
from app.schemas import (
    SystemSettingResponse,
    SystemSettingUpdate,
    UserResponse,
    ErrorResponse,
)

router = APIRouter()

_SENSITIVE_KEY_MARKERS = ("api_key", "secret", "password", "token", "private_key")


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in _SENSITIVE_KEY_MARKERS)


# Public & institution settings routes registered before /{key} so they are not shadowed
@router.get("/public/config", summary="Get public configuration")
async def get_public_config(
    db: AsyncSession = Depends(get_db),
):
    """Get public configuration settings (no auth required; excludes sensitive keys)."""
    result = await db.execute(
        select(SystemSetting).where(SystemSetting.is_public == True)
    )
    settings = result.scalars().all()

    config = {}
    for s in settings:
        if _is_sensitive_key(s.key):
            continue
        try:
            if s.value_type == "int":
                config[s.key] = int(s.value)
            elif s.value_type == "float":
                config[s.key] = float(s.value)
            elif s.value_type == "bool":
                config[s.key] = s.value.lower() in ("true", "1", "yes")
            elif s.value_type == "json":
                config[s.key] = json.loads(s.value)
            else:
                config[s.key] = s.value
        except (ValueError, json.JSONDecodeError):
            continue

    return config


@router.get("/institution", summary="Get institution settings")
async def get_institution_settings(
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_INSTITUTION_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Get institution settings."""
    from app.core.config import get_settings
    settings = get_settings()

    return {
        "name": settings.INSTITUTION_NAME,
        "logo_url": settings.INSTITUTION_LOGO_URL,
        "address": settings.INSTITUTION_ADDRESS,
        "contact_email": settings.INSTITUTION_CONTACT_EMAIL,
    }


@router.patch("/institution", summary="Update institution settings")
async def update_institution_settings(
    name: Optional[str] = None,
    logo_url: Optional[str] = None,
    address: Optional[str] = None,
    contact_email: Optional[str] = None,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_INSTITUTION_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Update institution settings (stored in database)."""
    updates = {}
    if name is not None:
        updates["institution_name"] = name
    if logo_url is not None:
        updates["institution_logo_url"] = logo_url
    if address is not None:
        updates["institution_address"] = address
    if contact_email is not None:
        updates["institution_contact_email"] = contact_email

    for key, value in updates.items():
        await upsert_setting(db, key, value)

    await db.commit()
    return {"message": "Institution settings updated"}


@router.get("", response_model=list[SystemSettingResponse], summary="List system settings")
async def list_settings(
    category: Optional[str] = None,
    is_public: Optional[bool] = None,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_SYSTEM_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """List system settings (admin only)."""
    query = select(SystemSetting)

    if category:
        query = query.where(SystemSetting.category == category)
    if is_public is not None:
        query = query.where(SystemSetting.is_public == is_public)

    query = query.order_by(SystemSetting.category, SystemSetting.key)

    result = await db.execute(query)
    settings_rows = result.scalars().all()

    responses = []
    for s in settings_rows:
        resp = SystemSettingResponse.model_validate(s)
        if _is_sensitive_key(resp.key):
            resp.value = mask_secret(resp.value)
        responses.append(resp)
    return responses


@router.get("/{key}", response_model=SystemSettingResponse, summary="Get system setting")
async def get_setting(
    key: str,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_SYSTEM_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Get a system setting by key."""
    if _is_sensitive_key(key):
        raise HTTPException(status_code=403, detail="Sensitive settings cannot be read via this endpoint")

    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()

    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")

    return SystemSettingResponse.model_validate(setting)


@router.patch("/{key}", response_model=SystemSettingResponse, summary="Update system setting")
async def update_setting(
    key: str,
    setting_data: SystemSettingUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_SYSTEM_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Update a system setting."""
    if _is_sensitive_key(key):
        raise HTTPException(status_code=403, detail="Sensitive settings must be updated via dedicated endpoints")

    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()

    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")

    setting.value = setting_data.value
    if setting_data.description is not None:
        setting.description = setting_data.description
    setting.updated_by = UUID(current_user.id)
    setting.updated_at = func.now()

    await db.commit()
    await db.refresh(setting)

    return SystemSettingResponse.model_validate(setting)


@router.post("", response_model=SystemSettingResponse, status_code=status.HTTP_201_CREATED, summary="Create system setting")
async def create_setting(
    key: str,
    value: str,
    value_type: str = "string",
    description: Optional[str] = None,
    is_public: bool = False,
    category: str = "general",
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_SYSTEM_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Create a new system setting."""
    if _is_sensitive_key(key):
        raise HTTPException(status_code=403, detail="Sensitive settings cannot be managed via this endpoint")

    existing = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Setting key already exists")

    setting = SystemSetting(
        key=key,
        value=value,
        value_type=value_type,
        description=description,
        is_public=is_public,
        category=category,
        updated_by=UUID(current_user.id),
    )
    db.add(setting)
    await db.commit()
    await db.refresh(setting)

    return SystemSettingResponse.model_validate(setting)


@router.delete("/{key}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete system setting")
async def delete_setting(
    key: str,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_SYSTEM_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Delete a system setting."""
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()

    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")

    await db.delete(setting)
    await db.commit()


async def upsert_setting(db: AsyncSession, key: str, value: str):
    """Upsert a system setting."""
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()

    if setting:
        setting.value = value
        setting.updated_at = func.now()
    else:
        setting = SystemSetting(key=key, value=value, value_type="string")
        db.add(setting)