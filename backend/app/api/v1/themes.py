"""
ThemeMath Backend - Themes API Routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from uuid import UUID

from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.models import Theme
from app.schemas import ThemeCreate, ThemeUpdate, ThemeResponse, PaginationParams

router = APIRouter()


@router.post("", response_model=ThemeResponse, status_code=status.HTTP_201_CREATED, summary="Create theme")
async def create_theme(
    theme_data: ThemeCreate,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Create a new custom theme."""
    # Check if theme name exists
    existing = await db.execute(select(Theme).where(Theme.name == theme_data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Theme name already exists")

    theme = Theme(
        **{**theme_data.model_dump(), "is_custom": True},
        created_by=UUID(current_user.id),
    )
    db.add(theme)
    await db.commit()
    await db.refresh(theme)

    return ThemeResponse.model_validate(theme)


@router.get("", response_model=list[ThemeResponse], summary="List themes")
async def list_themes(
    is_active: Optional[bool] = Query(None),
    is_custom: Optional[bool] = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all themes."""
    query = select(Theme)

    # System themes are shared; custom themes are private to their creator.
    if current_user.role.value != "super_admin":
        query = query.where(
            or_(Theme.is_custom == False, Theme.created_by == UUID(current_user.id))
        )

    if is_active is not None:
        query = query.where(Theme.is_active == is_active)
    if is_custom is not None:
        query = query.where(Theme.is_custom == is_custom)

    query = query.order_by(Theme.is_custom.desc(), Theme.display_name)

    result = await db.execute(query)
    themes = result.scalars().all()

    return [ThemeResponse.model_validate(t) for t in themes]


@router.get("/{theme_id}", response_model=ThemeResponse, summary="Get theme by ID")
async def get_theme(
    theme_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a theme by ID."""
    result = await db.execute(select(Theme).where(Theme.id == theme_id))
    theme = result.scalar_one_or_none()

    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")

    if (
        theme.is_custom
        and current_user.role.value != "super_admin"
        and theme.created_by != UUID(current_user.id)
    ):
        raise HTTPException(status_code=403, detail="Not authorized to view this theme")

    return ThemeResponse.model_validate(theme)


@router.patch("/{theme_id}", response_model=ThemeResponse, summary="Update theme")
async def update_theme(
    theme_id: UUID,
    theme_data: ThemeUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Update a theme."""
    result = await db.execute(select(Theme).where(Theme.id == theme_id))
    theme = result.scalar_one_or_none()

    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")

    # Only allow updating custom themes owned by user (or super_admin)
    if not theme.is_custom:
        raise HTTPException(status_code=400, detail="Cannot modify system themes")

    if current_user.role.value != "super_admin" and theme.created_by != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to modify this theme")

    update_data = theme_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(theme, field, value)

    await db.commit()
    await db.refresh(theme)

    return ThemeResponse.model_validate(theme)


@router.delete("/{theme_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete theme")
async def delete_theme(
    theme_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Delete a custom theme."""
    result = await db.execute(select(Theme).where(Theme.id == theme_id))
    theme = result.scalar_one_or_none()

    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")

    if not theme.is_custom:
        raise HTTPException(status_code=400, detail="Cannot delete system themes")

    if current_user.role.value != "super_admin" and theme.created_by != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to delete this theme")

    await db.delete(theme)
    await db.commit()