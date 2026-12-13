"""
ThemeMath Backend - Student API Routes
"""
from typing import Dict, Optional, List
from datetime import datetime, timezone
import time
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID
from collections import defaultdict, deque
from email_validator import validate_email, EmailNotValidError

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.core.security import generate_otp, hash_otp, verify_otp, mask_email
from app.models import (
    Student,
    EmailVerification,
    Campaign,
    CampaignStatus,
    QRToken,
    Question,
    QuestionStatus,
    StudentSession,
    CampaignVersion,
)
from app.schemas import (
    StudentResponse,
    EmailVerificationRequest,
    OTPVerificationRequest,
    OTPResponse,
    CampaignResponse,
    QuestionResponse,
    StudentSessionCreate,
    StudentSessionUpdate,
    StudentSessionResponse,
    StudentSessionDetail,
    StudentSessionStatus,
)
from app.services.email_service import send_otp_email

router = APIRouter()
settings = get_settings()

# OTP request rate limiting per IP + email
_otp_rate_limit: Dict[str, deque] = defaultdict(deque)


def _check_otp_rate_limit(client_id: str) -> bool:
    """Check if a client has exceeded OTP request rate limit."""
    now = time.time()
    window = settings.OTP_RESEND_COOLDOWN_SECONDS
    max_requests = 5

    client_times = _otp_rate_limit[client_id]
    while client_times and client_times[0] < now - window:
        client_times.popleft()

    if len(client_times) >= max_requests:
        return False

    client_times.append(now)
    return True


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
    client_ip = http_request.client.host if http_request.client else "unknown"
    client_id = f"{client_ip}:{request.email}"

    # Rate limit OTP requests per IP + email
    if not _check_otp_rate_limit(client_id):
        raise HTTPException(
            status_code=429,
            detail="Too many OTP requests. Please try again later.",
        )

    email = request.email.lower().strip()

    # Validate email format using email-validator
    try:
        email_info = validate_email(email)
        email = email_info.normalized
    except EmailNotValidError:
        raise HTTPException(
            status_code=400,
            detail="Invalid email address format",
        )

    # Validate email domain using properly parsed domain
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


# =============================================================================
# Student Session Endpoints
# =============================================================================

@router.post("/sessions", response_model=StudentSessionResponse, status_code=status.HTTP_201_CREATED, summary="Start student session")
async def start_student_session(
    session_data: StudentSessionCreate,
    email: str = Query(...),
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_STUDENT_SESSION)),
    http_request: Optional[Request] = None,
    db: AsyncSession = Depends(get_db),
):
    """Start a new student session for a campaign."""
    email = email.lower().strip()

    # Find student
    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()

    if not student or not student.is_verified:
        raise HTTPException(status_code=403, detail="Email not verified")

    # Verify campaign exists and is published
    campaign_result = await db.execute(
        select(Campaign).where(Campaign.id == session_data.campaign_id)
    )
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=403, detail="Campaign not published")

    # Check if student is verified for this campaign
    verify_result = await db.execute(
        select(EmailVerification).where(
            EmailVerification.student_id == student.id,
            EmailVerification.campaign_id == campaign.id,
            EmailVerification.verified_at.is_not(None),
        )
    )
    if not verify_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Email not verified for this campaign")

    # Check deadline
    if campaign.submission_deadline and campaign.submission_deadline < func.now():
        raise HTTPException(status_code=403, detail="Campaign submission deadline has passed")

    # Find the latest campaign version if not specified
    campaign_version_id = session_data.campaign_version_id
    if not campaign_version_id:
        version_result = await db.execute(
            select(CampaignVersion)
            .where(CampaignVersion.campaign_id == campaign.id)
            .order_by(CampaignVersion.version_number.desc())
        )
        latest_version = version_result.scalar_one_or_none()
        if latest_version:
            campaign_version_id = latest_version.id

    # Determine attempt number
    existing_sessions = await db.execute(
        select(StudentSession)
        .where(
            StudentSession.campaign_id == campaign.id,
            StudentSession.student_id == student.id,
        )
        .order_by(StudentSession.attempt_number.desc())
    )
    last_session = existing_sessions.scalar_one_or_none()

    attempt_number = 1
    if last_session:
        attempt_number = last_session.attempt_number + 1

    # Check if resubmission is allowed
    if attempt_number > 1 and not campaign.resubmission_allowed:
        raise HTTPException(status_code=400, detail="Resubmission not allowed for this campaign")

    if campaign.max_resubmissions > 0 and attempt_number > campaign.max_resubmissions + 1:
        raise HTTPException(status_code=400, detail="Maximum attempts exceeded")

    # Create session
    session = StudentSession(
        campaign_id=campaign.id,
        student_id=student.id,
        campaign_version_id=campaign_version_id,
        attempt_number=attempt_number,
        status=StudentSessionStatus.ACTIVE,
        started_at=func.now(),
        ip_address=http_request.client.host if http_request and http_request.client else None,
        user_agent=http_request.headers.get("user-agent") if http_request else None,
        current_answers={},
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return StudentSessionResponse.model_validate(session)


@router.patch("/sessions/{session_id}", response_model=StudentSessionResponse, summary="Update student session (auto-save)")
async def update_student_session(
    session_id: UUID,
    session_data: StudentSessionUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_STUDENT_SESSION)),
    db: AsyncSession = Depends(get_db),
):
    """Update student session (auto-save answers, update time spent)."""
    result = await db.execute(select(StudentSession).where(StudentSession.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status != StudentSessionStatus.ACTIVE:
        raise HTTPException(status_code=400, detail=f"Cannot update session with status {session.status}")

    update_data = session_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(session, field, value)

    await db.commit()
    await db.refresh(session)

    return StudentSessionResponse.model_validate(session)


@router.post("/sessions/{session_id}/submit", response_model=StudentSessionResponse, summary="Submit student session")
async def submit_student_session(
    session_id: UUID,
    time_taken_seconds: Optional[int] = None,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_STUDENT_SESSION)),
    db: AsyncSession = Depends(get_db),
):
    """Submit a student session, finalizing answers."""
    result = await db.execute(select(StudentSession).where(StudentSession.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.status != StudentSessionStatus.ACTIVE:
        raise HTTPException(status_code=400, detail=f"Cannot submit session with status {session.status}")

    session.status = StudentSessionStatus.SUBMITTED
    session.submitted_at = func.now()
    if time_taken_seconds is not None:
        session.time_spent_seconds = time_taken_seconds

    await db.commit()
    await db.refresh(session)

    return StudentSessionResponse.model_validate(session)


@router.get("/sessions/{session_id}", response_model=StudentSessionDetail, summary="Get student session detail")
async def get_student_session(
    session_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_STUDENT_SESSION)),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed student session with current answers."""
    result = await db.execute(select(StudentSession).where(StudentSession.id == session_id))
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return StudentSessionDetail.model_validate(session)


@router.get("/campaigns/{campaign_id}/sessions", response_model=List[StudentSessionResponse], summary="List student sessions for campaign")
async def list_student_sessions(
    campaign_id: UUID,
    student_id: Optional[UUID] = None,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_SUBMISSIONS)),
    db: AsyncSession = Depends(get_db),
):
    """List all sessions for a campaign (optionally filtered by student)."""
    query = select(StudentSession).where(StudentSession.campaign_id == campaign_id)

    if student_id:
        query = query.where(StudentSession.student_id == student_id)

    query = query.order_by(StudentSession.started_at.desc())
    result = await db.execute(query)
    sessions = result.scalars().all()

    return [StudentSessionResponse.model_validate(s) for s in sessions]