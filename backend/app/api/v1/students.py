"""
ThemeMath Backend - Student API Routes
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import (
    STUDENT_SESSION_COOKIE_NAME,
    get_verified_student_token_payload,
)
from app.core.security import (
    create_student_session_token,
    generate_otp,
    hash_otp,
    verify_otp,
    mask_email,
)
from app.models import (
    Student,
    EmailVerification,
    Campaign,
    CampaignStatus,
    QRToken,
    Question,
    QuestionStatus,
)
from app.schemas import (
    StudentResponse,
    EmailVerificationRequest,
    OTPVerificationRequest,
    OTPResponse,
    CampaignResponse,
    StudentQuestionResponse,
)
from app.services.email_service import send_otp_email

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


async def _resolve_campaign_id(db: AsyncSession, campaign_token: Optional[str]) -> Optional[UUID]:
    """Resolve a QR token string or campaign UUID string to a campaign UUID.

    Only active, unexpired QR tokens attached to published campaigns are
    accepted; the UUID fallback is likewise restricted to published campaigns
    so OTPs cannot be requested for drafts or revoked campaigns.
    """
    if not campaign_token:
        return None

    qr_result = await db.execute(
        select(QRToken, Campaign)
        .join(Campaign, QRToken.campaign_id == Campaign.id)
        .where(QRToken.token == campaign_token)
    )
    qr_row = qr_result.first()
    if qr_row:
        qr_token, campaign = qr_row
        if not qr_token.is_active:
            raise HTTPException(status_code=403, detail="Campaign access revoked")
        if qr_token.expires_at and qr_token.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=403, detail="Campaign expired")
        if campaign.status != CampaignStatus.PUBLISHED:
            raise HTTPException(status_code=403, detail="Campaign not published")
        return campaign.id

    try:
        campaign_uuid = UUID(campaign_token)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid campaign token")

    campaign = await db.scalar(select(Campaign).where(Campaign.id == campaign_uuid))
    if not campaign or campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=404, detail="Invalid campaign token")
    return campaign_uuid


@router.get("/campaign/{token}", response_model=CampaignResponse, summary="Get campaign by QR token (public)")
async def get_campaign_by_token(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    """Get campaign details by QR token (public endpoint for students)."""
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

    # Get approved questions count
    approved_count = await db.scalar(
        select(func.count(Question.id)).where(
            Question.campaign_id == campaign.id,
            Question.status == QuestionStatus.APPROVED,
        )
    ) or 0

    resp = CampaignResponse.model_validate(campaign)
    resp.approved_questions_count = approved_count
    return resp


@router.post("/request-otp", response_model=OTPResponse, summary="Request OTP for email verification")
async def request_otp(
    request: EmailVerificationRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Request OTP for email verification."""
    email = request.email.lower().strip()

    # Validate email domain
    domain = email.split("@")[-1]
    if domain not in settings.allowed_email_domains:
        raise HTTPException(
            status_code=400,
            detail=f"Email domain not allowed. Allowed domains: {', '.join(settings.allowed_email_domains)}",
        )

    # Find or create student
    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()

    if not student:
        student = Student(
            email=email,
            email_domain=domain,
            is_verified=False,
        )
        db.add(student)
        await db.flush()

    campaign_id = await _resolve_campaign_id(db, request.campaign_token)

    # Check for existing valid OTP
    existing_query = select(EmailVerification).where(
        EmailVerification.student_id == student.id,
        EmailVerification.verified_at.is_(None),
        EmailVerification.expires_at > func.now(),
    )
    if campaign_id is not None:
        existing_query = existing_query.where(EmailVerification.campaign_id == campaign_id)
    else:
        existing_query = existing_query.where(EmailVerification.campaign_id.is_(None))
    existing_query = existing_query.order_by(EmailVerification.created_at.desc())

    existing_otp = await db.execute(existing_query)
    existing_list = existing_otp.scalars().all()
    existing = existing_list[0] if existing_list else None

    if existing:
        # Check resend cooldown
        cooldown_elapsed = (datetime.now(timezone.utc) - existing.created_at).total_seconds()
        if cooldown_elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
            raise HTTPException(
                status_code=429,
                detail=f"Please wait {settings.OTP_RESEND_COOLDOWN_SECONDS - int(cooldown_elapsed)} seconds before requesting another OTP",
            )
        # Invalidate previous unverified OTPs once cooldown passes
        now = datetime.now(timezone.utc)
        for old_ver in existing_list:
            old_ver.expires_at = now

    # Generate new OTP
    otp = generate_otp(settings.OTP_LENGTH)
    otp_hash = hash_otp(otp)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)

    # Create verification record
    verification = EmailVerification(
        student_id=student.id,
        campaign_id=campaign_id,
        email=email,
        otp_hash=otp_hash,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        expires_at=expires_at,
        ip_address=http_request.client.host if http_request.client else None,
        user_agent=http_request.headers.get("user-agent"),
    )
    db.add(verification)
    await db.commit()

    # Send OTP email
    try:
        await send_otp_email(email, otp, settings.OTP_EXPIRY_MINUTES)
    except Exception as e:
        logger.error("Failed to send OTP email to %s: %s", mask_email(email), e)

    return OTPResponse(
        success=True,
        message=f"OTP sent to {mask_email(email)}",
        verification_id=verification.id,
        expires_at=verification.expires_at,
    )


@router.post("/verify-otp", response_model=OTPResponse, summary="Verify OTP")
async def verify_otp_endpoint(
    request: OTPVerificationRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Verify OTP, mark email as verified, and issue a signed student session token."""
    email = request.email.lower().strip()
    campaign_id = await _resolve_campaign_id(db, request.campaign_token)

    # Find student
    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()

    if not student:
        raise HTTPException(status_code=400, detail="Invalid email or OTP.")

    # Find verification record
    query = select(EmailVerification).where(
        EmailVerification.student_id == student.id,
        EmailVerification.verified_at.is_(None),
        EmailVerification.expires_at > func.now(),
    )

    if campaign_id is not None:
        query = query.where(EmailVerification.campaign_id == campaign_id)
    else:
        # Never let a campaign-scoped OTP be consumed by an unscoped
        # verification request (or vice versa).
        query = query.where(EmailVerification.campaign_id.is_(None))

    # Serialize concurrent verification attempts for the same row so the
    # attempt counter cannot be bypassed by racing requests.
    query = query.order_by(EmailVerification.created_at.desc()).limit(1).with_for_update()
    result = await db.execute(query)
    verification = result.scalar_one_or_none()

    if not verification:
        raise HTTPException(status_code=404, detail="No valid OTP found. Please request a new one.")

    # Check attempts
    if verification.attempts >= verification.max_attempts:
        raise HTTPException(status_code=429, detail="Maximum OTP attempts exceeded. Please request a new OTP.")

    # Verify OTP
    if not verify_otp(request.otp, verification.otp_hash):
        verification.attempts += 1
        await db.commit()
        remaining = verification.max_attempts - verification.attempts
        raise HTTPException(
            status_code=400,
            detail=f"Invalid OTP. {remaining} attempts remaining.",
        )

    # Mark as verified
    verification.verified_at = func.now()
    student.is_verified = True
    student.verified_at = func.now()
    if not student.display_name:
        student.display_name = email.split("@")[0][:20]
    await db.commit()

    student_token = create_student_session_token(
        student_id=str(student.id),
        email=student.email,
        campaign_id=str(verification.campaign_id) if verification.campaign_id else None,
    )
    response.set_cookie(
        key=STUDENT_SESSION_COOKIE_NAME,
        value=student_token,
        httponly=settings.SESSION_COOKIE_HTTPONLY,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        max_age=4 * 3600,
    )

    return OTPResponse(
        success=True,
        message="Email verified successfully",
        verification_id=verification.id,
        student_token=student_token,
    )


@router.get("/campaign/{token}/questions", response_model=list[StudentQuestionResponse], summary="Get campaign questions (requires verified student session)")
async def get_campaign_questions(
    token: str,
    student_payload: dict = Depends(get_verified_student_token_payload),
    db: AsyncSession = Depends(get_db),
):
    """Get campaign questions after OTP verification without exposing answers."""
    email = str(student_payload["email"]).lower().strip()

    # Validate QR token
    qr_result = await db.execute(
        select(QRToken, Campaign)
        .join(Campaign, QRToken.campaign_id == Campaign.id)
        .where(QRToken.token == token)
    )
    qr_row = qr_result.first()

    if not qr_row:
        raise HTTPException(status_code=404, detail="Invalid QR code")

    qr_token, campaign = qr_row

    if not qr_token.is_active or campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=403, detail="Campaign not accessible")

    if qr_token.expires_at and qr_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=403, detail="Campaign expired")

    token_campaign_id = student_payload.get("campaign_id")
    if token_campaign_id and str(campaign.id) != str(token_campaign_id):
        raise HTTPException(status_code=403, detail="Session not valid for this campaign")

    # Verify student is verified for this campaign
    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()

    if not student or not student.is_verified:
        raise HTTPException(status_code=403, detail="Email not verified")

    # Check verification for this campaign
    verify_result = await db.execute(
        select(EmailVerification).where(
            EmailVerification.student_id == student.id,
            EmailVerification.campaign_id == campaign.id,
            EmailVerification.verified_at.is_not(None),
        ).limit(1)
    )
    if not verify_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Email not verified for this campaign")

    # Get approved questions (answers/solutions omitted via StudentQuestionResponse)
    questions_result = await db.execute(
        select(Question)
        .where(Question.campaign_id == campaign.id, Question.status == QuestionStatus.APPROVED)
        .order_by(Question.question_number)
    )
    questions = questions_result.scalars().all()

    return [StudentQuestionResponse.model_validate(q) for q in questions]