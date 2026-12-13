"""
ThemeMath Backend - System Settings API Routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.core.database import get_db
from app.core.encryption import encrypt, decrypt, is_configured
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.models import SystemSetting, User, UserRole
from app.schemas import (
    SystemSettingResponse,
    SystemSettingUpdate,
    UserResponse,
    ErrorResponse,
)

router = APIRouter()

# Settings whose values are sensitive and must be encrypted at rest.
_SENSITIVE_SETTING_KEYS = {
    "openrouter_api_key",
    "anthropic_api_key",
    "smtp_password",
}


async def _read_setting_async(db: AsyncSession, key: str) -> Optional[str]:
    """Read and decrypt a system setting value."""
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()
    if not setting:
        return None
    value = setting.value
    if key in _SENSITIVE_SETTING_KEYS and value:
        if not is_configured():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="ENCRYPTION_KEY is not configured; cannot read sensitive settings",
            )
        try:
            return decrypt(value)
        except ValueError:
            return value
    return value


async def _write_setting_async(db: AsyncSession, key: str, value: str) -> None:
    """Write a system setting, encrypting sensitive values at rest."""
    if key in _SENSITIVE_SETTING_KEYS:
        if not is_configured():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="ENCRYPTION_KEY is not configured; cannot store sensitive settings",
            )
        value = encrypt(value)

    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()

    if setting:
        setting.value = value
        setting.updated_at = func.now()
    else:
        setting = SystemSetting(key=key, value=value, value_type="string")
        db.add(setting)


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
    settings = result.scalars().all()

    response = []
    for s in settings:
        value = s.value
        if s.key in _SENSITIVE_SETTING_KEYS and value:
            if is_configured():
                try:
                    value = decrypt(value)
                except ValueError:
                    pass
        response.append(SystemSettingResponse(
            id=s.id,
            key=s.key,
            value=value,
            value_type=s.value_type,
            description=s.description,
            is_public=s.is_public,
            category=s.category,
            updated_by=s.updated_by,
            updated_at=s.updated_at,
        ))
    return response


@router.get("/{key}", response_model=SystemSettingResponse, summary="Get system setting")
async def get_setting(
    key: str,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_SYSTEM_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Get a system setting by key."""
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()

    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")

    value = setting.value
    if setting.key in _SENSITIVE_SETTING_KEYS and value:
        if is_configured():
            try:
                value = decrypt(value)
            except ValueError:
                pass

    return SystemSettingResponse(
        id=setting.id,
        key=setting.key,
        value=value,
        value_type=setting.value_type,
        description=setting.description,
        is_public=setting.is_public,
        category=setting.category,
        updated_by=setting.updated_by,
        updated_at=setting.updated_at,
    )


@router.patch("/{key}", response_model=SystemSettingResponse, summary="Update system setting")
async def update_setting(
    key: str,
    setting_data: SystemSettingUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_SYSTEM_SETTINGS)),
    db: AsyncSession = Depends(get_db),
):
    """Update a system setting."""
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


# Public settings endpoint (for frontend configuration)
@router.get("/public/config", summary="Get public configuration")
async def get_public_config(
    db: AsyncSession = Depends(get_db),
):
    """Get public configuration settings (no auth required)."""
    result = await db.execute(
        select(SystemSetting).where(SystemSetting.is_public == True)
    )
    settings = result.scalars().all()

    config = {}
    for s in settings:
        # Convert value based on type
        if s.value_type == "int":
            config[s.key] = int(s.value)
        elif s.value_type == "float":
            config[s.key] = float(s.value)
        elif s.value_type == "bool":
            config[s.key] = s.value.lower() in ("true", "1", "yes")
        elif s.value_type == "json":
            import json
            config[s.key] = json.loads(s.value)
        else:
            config[s.key] = s.value

    return config


# Institution settings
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


from sqlalchemy import func