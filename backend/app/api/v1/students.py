"""
ThemeMath Backend - Student API Routes
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import generate_otp, hash_otp, verify_otp, mask_email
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
    QuestionResponse,
)
from app.services.email_service import send_otp_email

router = APIRouter()
settings = get_settings()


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

    if qr_token.expires_at and qr_token.expires_at < func.now():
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

    # Check for existing valid OTP
    existing_otp = await db.execute(
        select(EmailVerification).where(
            EmailVerification.student_id == student.id,
            EmailVerification.campaign_id == UUID(request.campaign_token) if request.campaign_token else None,
            EmailVerification.verified_at.is_(None),
            EmailVerification.expires_at > func.now(),
        )
    )
    existing = existing_otp.scalar_one_or_none()

    if existing:
        # Check resend cooldown
        from datetime import datetime, timezone
        cooldown_elapsed = (datetime.now(timezone.utc) - existing.created_at).total_seconds()
        if cooldown_elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
            raise HTTPException(
                status_code=429,
                detail=f"Please wait {settings.OTP_RESEND_COOLDOWN_SECONDS - int(cooldown_elapsed)} seconds before requesting another OTP",
            )

    # Generate new OTP
    otp = generate_otp(settings.OTP_LENGTH)
    otp_hash = hash_otp(otp)

    # Create verification record
    verification = EmailVerification(
        student_id=student.id,
        campaign_id=UUID(request.campaign_token) if request.campaign_token else None,
        email=email,
        otp_hash=otp_hash,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        expires_at=func.now() + func.make_interval(mins=settings.OTP_EXPIRY_MINUTES),
        ip_address=http_request.client.host if http_request.client else None,
        user_agent=http_request.headers.get("user-agent"),
    )
    db.add(verification)
    await db.commit()

    # Send OTP email
    try:
        await send_otp_email(email, otp, settings.OTP_EXPIRY_MINUTES)
    except Exception as e:
        # Log error but don't expose to user
        print(f"Failed to send OTP email: {e}")

    return OTPResponse(
        success=True,
        message=f"OTP sent to {mask_email(email)}",
        verification_id=verification.id,
        expires_at=verification.expires_at,
    )


@router.post("/verify-otp", response_model=OTPResponse, summary="Verify OTP")
async def verify_otp_endpoint(
    request: OTPVerificationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify OTP and mark email as verified."""
    email = request.email.lower().strip()

    # Find student
    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()

    if not student:
        raise HTTPException(status_code=404, detail="Email not found")

    # Find verification record
    query = select(EmailVerification).where(
        EmailVerification.student_id == student.id,
        EmailVerification.verified_at.is_(None),
        EmailVerification.expires_at > func.now(),
    )

    if request.campaign_token:
        query = query.where(EmailVerification.campaign_id == UUID(request.campaign_token))

    query = query.order_by(EmailVerification.created_at.desc())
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

    return OTPResponse(
        success=True,
        message="Email verified successfully",
        verification_id=verification.id,
    )


@router.get("/campaign/{token}/questions", response_model=list[QuestionResponse], summary="Get campaign questions (requires verified email)")
async def get_campaign_questions(
    token: str,
    email: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get campaign questions after email verification."""
    email = email.lower().strip()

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
        )
    )
    if not verify_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Email not verified for this campaign")

    # Get approved questions
    questions_result = await db.execute(
        select(Question)
        .where(Question.campaign_id == campaign.id, Question.status == QuestionStatus.APPROVED)
        .order_by(Question.question_number)
    )
    questions = questions_result.scalars().all()

    return [QuestionResponse.model_validate(q) for q in questions]