"""
ThemeMath Backend - Posters API Routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from uuid import UUID

from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.models import Poster, Question, PosterMode, PosterTemplate, Campaign, CampaignStatus
from app.services.poster_generator import PosterGenerator
from app.schemas import (
    PosterCreate,
    PosterUpdate,
    PosterResponse,
    PosterExportRequest,
    PosterTemplateCreate,
    PosterTemplateUpdate,
    PosterTemplateResponse,
    PosterFormat,
)

router = APIRouter()


async def _require_template_access(
    db: AsyncSession, template_id: Optional[UUID], current_user: CurrentUser
) -> None:
    """Ensure a poster only references a system template or the caller's own."""
    if template_id is None:
        return
    result = await db.execute(select(PosterTemplate).where(PosterTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    if template.is_system:
        return
    if current_user.role.value != "super_admin" and template.created_by != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to use this template")


@router.post("", response_model=PosterResponse, status_code=status.HTTP_201_CREATED, summary="Create poster")
async def create_poster(
    poster_data: PosterCreate,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_POSTERS)),
    db: AsyncSession = Depends(get_db),
):
    """Create a new poster for a campaign."""
    # Verify campaign exists
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == poster_data.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    await _require_template_access(db, poster_data.template_id, current_user)

    poster = Poster(
        **poster_data.model_dump(),
        generated_by=UUID(current_user.id),
    )
    db.add(poster)
    await db.commit()
    await db.refresh(poster)

    return PosterResponse.model_validate(poster)


@router.get("/campaign/{campaign_id}", response_model=list[PosterResponse], summary="List posters for campaign")
async def list_posters(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_POSTER_STUDIO)),
    db: AsyncSession = Depends(get_db),
):
    """List all posters for a campaign."""
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    result = await db.execute(
        select(Poster).where(Poster.campaign_id == campaign_id).order_by(Poster.created_at.desc())
    )
    posters = result.scalars().all()

    return [PosterResponse.model_validate(p) for p in posters]


# Poster Templates (registered before /{poster_id} so /templates is not shadowed)
@router.post("/templates", response_model=PosterTemplateResponse, status_code=status.HTTP_201_CREATED, summary="Create poster template")
async def create_poster_template(
    template_data: PosterTemplateCreate,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_POSTERS)),
    db: AsyncSession = Depends(get_db),
):
    """Create a new poster template."""
    try:
        PosterGenerator.validate_template_source(template_data.latex_template)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    template = PosterTemplate(
        **template_data.model_dump(),
        created_by=UUID(current_user.id),
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)

    return PosterTemplateResponse.model_validate(template)


@router.get("/templates", response_model=list[PosterTemplateResponse], summary="List poster templates")
async def list_poster_templates(
    mode: Optional[PosterMode] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_POSTER_STUDIO)),
    db: AsyncSession = Depends(get_db),
):
    """List poster templates."""
    query = select(PosterTemplate)

    # System templates are shared; custom templates are private to their owner
    # (matches the ownership check in GET /templates/{template_id}).
    if current_user.role.value != "super_admin":
        query = query.where(
            or_(
                PosterTemplate.is_system == True,
                PosterTemplate.created_by == UUID(current_user.id),
            )
        )

    if mode:
        query = query.where(PosterTemplate.mode == mode)
    if is_active is not None:
        query = query.where(PosterTemplate.is_active == is_active)

    query = query.order_by(PosterTemplate.is_system.desc(), PosterTemplate.name)

    result = await db.execute(query)
    templates = result.scalars().all()

    return [PosterTemplateResponse.model_validate(t) for t in templates]


@router.get("/templates/{template_id}", response_model=PosterTemplateResponse, summary="Get poster template")
async def get_poster_template(
    template_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_POSTER_STUDIO)),
    db: AsyncSession = Depends(get_db),
):
    """Get a poster template by ID."""
    result = await db.execute(select(PosterTemplate).where(PosterTemplate.id == template_id))
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    if not template.is_system and current_user.role.value != "super_admin" and template.created_by != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    return PosterTemplateResponse.model_validate(template)


@router.patch("/templates/{template_id}", response_model=PosterTemplateResponse, summary="Update poster template")
async def update_poster_template(
    template_id: UUID,
    template_data: PosterTemplateUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_POSTERS)),
    db: AsyncSession = Depends(get_db),
):
    """Update a poster template."""
    result = await db.execute(select(PosterTemplate).where(PosterTemplate.id == template_id))
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    if template.is_system:
        raise HTTPException(status_code=400, detail="Cannot modify system templates")

    if current_user.role.value != "super_admin" and template.created_by != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    update_data = template_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(template, field, value)

    await db.commit()
    await db.refresh(template)

    return PosterTemplateResponse.model_validate(template)


@router.delete("/templates/{template_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete poster template")
async def delete_poster_template(
    template_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_POSTERS)),
    db: AsyncSession = Depends(get_db),
):
    """Delete a poster template."""
    result = await db.execute(select(PosterTemplate).where(PosterTemplate.id == template_id))
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    if template.is_system:
        raise HTTPException(status_code=400, detail="Cannot delete system templates")

    if current_user.role.value != "super_admin" and template.created_by != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    await db.delete(template)
    await db.commit()


@router.get("/{poster_id}", response_model=PosterResponse, summary="Get poster by ID")
async def get_poster(
    poster_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_POSTER_STUDIO)),
    db: AsyncSession = Depends(get_db),
):
    """Get a poster by ID."""
    result = await db.execute(select(Poster).where(Poster.id == poster_id))
    poster = result.scalar_one_or_none()

    if not poster:
        raise HTTPException(status_code=404, detail="Poster not found")

    # Check campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == poster.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    return PosterResponse.model_validate(poster)


@router.patch("/{poster_id}", response_model=PosterResponse, summary="Update poster")
async def update_poster(
    poster_id: UUID,
    poster_data: PosterUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.EDIT_POSTERS)),
    db: AsyncSession = Depends(get_db),
):
    """Update a poster."""
    result = await db.execute(select(Poster).where(Poster.id == poster_id))
    poster = result.scalar_one_or_none()

    if not poster:
        raise HTTPException(status_code=404, detail="Poster not found")

    # Check campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == poster.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    update_data = poster_data.model_dump(exclude_unset=True)
    if "template_id" in update_data:
        await _require_template_access(db, update_data["template_id"], current_user)
    for field, value in update_data.items():
        setattr(poster, field, value)

    await db.commit()
    await db.refresh(poster)

    return PosterResponse.model_validate(poster)


@router.post("/{poster_id}/export", response_model=PosterResponse, summary="Export poster")
async def export_poster(
    poster_id: UUID,
    export_request: PosterExportRequest,
    current_user: CurrentUser = Depends(require_permission(Permission.EXPORT_POSTERS)),
    db: AsyncSession = Depends(get_db),
):
    """Export a poster to PDF/PNG using services/poster_generator.py."""
    result = await db.execute(select(Poster).where(Poster.id == poster_id))
    poster = result.scalar_one_or_none()

    if not poster:
        raise HTTPException(status_code=404, detail="Poster not found")

    # Verify the campaign still exists and user has access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == poster.campaign_id))
    campaign = campaign_result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    await _require_template_access(db, poster.template_id, current_user)

    questions_result = await db.execute(
        select(Question).where(Question.campaign_id == poster.campaign_id).order_by(Question.question_number)
    )
    questions = questions_result.scalars().all()

    generator = PosterGenerator()
    results = generator.generate_poster(poster, campaign, questions)

    poster.latex_source = results.get("latex")
    poster.pdf_path = results.get("pdf_path")
    poster.png_path = results.get("png_path")
    await db.commit()

    return PosterResponse.model_validate(poster)


@router.delete("/{poster_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete poster")
async def delete_poster(
    poster_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_POSTERS)),
    db: AsyncSession = Depends(get_db),
):
    """Delete a poster."""
    result = await db.execute(select(Poster).where(Poster.id == poster_id))
    poster = result.scalar_one_or_none()

    if not poster:
        raise HTTPException(status_code=404, detail="Poster not found")

    # Check campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == poster.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    await db.delete(poster)
    await db.commit()