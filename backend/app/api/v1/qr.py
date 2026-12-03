"""
ThemeMath Backend - QR Codes API Routes
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.core.config import get_settings
from app.services.qr_generator import QRCodeGenerator
from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.core.security import generate_qr_token
from app.models import QRToken, Campaign, CampaignStatus
from app.schemas import QRTokenResponse, QRCodeExportRequest

router = APIRouter()
settings = get_settings()


@router.get("/campaign/{campaign_id}", response_model=QRTokenResponse, summary="Get QR token for campaign")
async def get_qr_token(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_QR_MANAGEMENT)),
    db: AsyncSession = Depends(get_db),
):
    """Get the QR token for a campaign."""
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    result = await db.execute(select(QRToken).where(QRToken.campaign_id == campaign_id))
    qr_token = result.scalar_one_or_none()

    if not qr_token:
        raise HTTPException(status_code=404, detail="QR token not found")

    qr_url = f"{settings.QR_CODE_BASE_URL}/{qr_token.token}"
    return QRTokenResponse(
        id=qr_token.id,
        campaign_id=qr_token.campaign_id,
        token=qr_token.token,
        qr_url=qr_url,
        is_active=qr_token.is_active,
        expires_at=qr_token.expires_at,
        scan_count=qr_token.scan_count,
        last_scanned_at=qr_token.last_scanned_at,
        created_at=qr_token.created_at,
        revoked_at=qr_token.revoked_at,
    )


@router.post("/campaign/{campaign_id}/generate", response_model=QRTokenResponse, summary="Generate QR token for campaign")
async def generate_qr_token_endpoint(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.GENERATE_QR)),
    db: AsyncSession = Depends(get_db),
):
    """Generate a new QR token for a campaign."""
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=400, detail="Campaign must be published to generate QR code")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Check if token already exists
    existing = await db.execute(select(QRToken).where(QRToken.campaign_id == campaign_id))
    qr_token = existing.scalar_one_or_none()

    if qr_token:
        # Regenerate token
        qr_token.token = generate_qr_token()
        qr_token.is_active = True
        qr_token.revoked_at = None
    else:
        qr_token = QRToken(
            campaign_id=campaign_id,
            token=generate_qr_token(),
            is_active=True,
        )
        db.add(qr_token)

    await db.commit()
    await db.refresh(qr_token)

    qr_url = f"{settings.QR_CODE_BASE_URL}/{qr_token.token}"
    return QRTokenResponse(
        id=qr_token.id,
        campaign_id=qr_token.campaign_id,
        token=qr_token.token,
        qr_url=qr_url,
        is_active=qr_token.is_active,
        expires_at=qr_token.expires_at,
        scan_count=qr_token.scan_count,
        last_scanned_at=qr_token.last_scanned_at,
        created_at=qr_token.created_at,
        revoked_at=qr_token.revoked_at,
    )


@router.post("/campaign/{campaign_id}/regenerate", response_model=QRTokenResponse, summary="Regenerate QR token")
async def regenerate_qr_token(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.REGENERATE_QR)),
    db: AsyncSession = Depends(get_db),
):
    """Regenerate QR token for a campaign (invalidates old one)."""
    return await generate_qr_token_endpoint(campaign_id, current_user, db)


@router.post("/campaign/{campaign_id}/revoke", response_model=QRTokenResponse, summary="Revoke QR token")
async def revoke_qr_token(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.REVOKE_QR)),
    db: AsyncSession = Depends(get_db),
):
    """Revoke QR token for a campaign."""
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    result = await db.execute(select(QRToken).where(QRToken.campaign_id == campaign_id))
    qr_token = result.scalar_one_or_none()

    if not qr_token:
        raise HTTPException(status_code=404, detail="QR token not found")

    qr_token.is_active = False
    qr_token.revoked_at = func.now()
    qr_token.revoked_by = UUID(current_user.id)
    await db.commit()
    await db.refresh(qr_token)

    qr_url = f"{settings.QR_CODE_BASE_URL}/{qr_token.token}"
    return QRTokenResponse(
        id=qr_token.id,
        campaign_id=qr_token.campaign_id,
        token=qr_token.token,
        qr_url=qr_url,
        is_active=qr_token.is_active,
        expires_at=qr_token.expires_at,
        scan_count=qr_token.scan_count,
        last_scanned_at=qr_token.last_scanned_at,
        created_at=qr_token.created_at,
        revoked_at=qr_token.revoked_at,
    )


@router.post("/export", summary="Export QR code as image")
async def export_qr_code(
    export_request: QRCodeExportRequest,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_QR_MANAGEMENT)),
    db: AsyncSession = Depends(get_db),
):
    """Export QR code as PNG or SVG. Implementation in services/qr_generator.py"""
    # Verify campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == export_request.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Get QR token
    qr_result = await db.execute(select(QRToken).where(QRToken.campaign_id == export_request.campaign_id))
    qr_token = qr_result.scalar_one_or_none()

    if not qr_token:
        raise HTTPException(status_code=404, detail="QR token not found")

    generator = QRCodeGenerator()
    qr_data = generator.generate_campaign_qr(qr_token.token, str(campaign.id))

    if export_request.format == "png":
        generator.save_qr_png(
            qr_data["qr_url"], qr_data["png_filename"],
            size=export_request.size, border=export_request.border,
            error_correction=export_request.error_correction,
        )
    else:
        generator.save_qr_svg(
            qr_data["qr_url"], qr_data["svg_filename"],
            size=export_request.size, border=export_request.border,
            error_correction=export_request.error_correction,
        )

    return {
        "campaign_id": str(campaign.id),
        "token": qr_token.token,
        "qr_url": qr_data["qr_url"],
        "png_path": qr_data["png_path"],
        "svg_path": qr_data["svg_path"],
        "format": export_request.format,
    }


@router.get("/validate/{token}", summary="Validate QR token (public endpoint)")
async def validate_qr_token(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    """Validate a QR token (public endpoint for student access)."""
    result = await db.execute(
        select(QRToken, Campaign)
        .join(Campaign, QRToken.campaign_id == Campaign.id)
        .where(QRToken.token == token)
    )
    row = result.first()

    if not row:
        raise HTTPException(status_code=404, detail="Invalid QR code")

    qr_token, campaign = row

    if not qr_token.is_active:
        raise HTTPException(status_code=403, detail="Campaign access revoked")

    if qr_token.expires_at and qr_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=403, detail="Campaign expired")

    if campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=403, detail="Campaign not published")

    # Increment scan count
    qr_token.scan_count += 1
    qr_token.last_scanned_at = func.now()
    await db.commit()

    return {
        "valid": True,
        "campaign_id": str(campaign.id),
        "campaign_title": campaign.title,
        "theme": campaign.theme,
        "description": campaign.description,
        "instructions": campaign.instructions,
        "duration_minutes": campaign.duration_minutes,
        "number_of_questions": campaign.number_of_questions,
    }