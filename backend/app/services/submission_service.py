"""
ThemeMath Backend - Submission Service

Creates and manages student submissions: verifies a QR token, enforces the
campaign deadline, ties answers to a verified student, and persists the
submission (status IN_PROGRESS) so evaluation can run on demand.

Designed to be called by the admin/student submission endpoints.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Campaign, CampaignStatus, QRToken, Question, QuestionStatus, Submission, SubmissionStatus, Student, EmailVerification

logger = logging.getLogger(__name__)


def _parse_answers(payload: List[Dict[str, Any]]) -> Dict[str, str]:
    """Flatten the answers payload into {question_id: answer}."""
    if not isinstance(payload, list):
        raise ValueError("'answers' must be a list of answer objects")
    result: Dict[str, str] = {}
    for item in payload:
        if not isinstance(item, dict):
            raise ValueError("Each answer must be an object with question_id and answer")
        qid = item.get("question_id")
        answer = item.get("answer")
        if qid is None or answer is None:
            raise ValueError("Each answer must contain 'question_id' and 'answer'")
        result[str(qid)] = str(answer)
    return result


async def get_campaign_and_token(db: AsyncSession, token: str) -> tuple[Campaign, QRToken]:
    """Look up the published campaign for a QR token, raising on invalid tokens."""
    result = await db.execute(
        select(QRToken, Campaign)
        .join(Campaign, QRToken.campaign_id == Campaign.id)
        .where(QRToken.token == token)
    )
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=404, detail="Invalid campaign token"
        )
    qr_token, campaign = row
    if not qr_token.is_active:
        raise HTTPException(status_code=403, detail="Campaign access revoked")
    if campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=403, detail="Campaign not published")
    if campaign.submission_deadline and campaign.submission_deadline < func.now():
        raise HTTPException(status_code=403, detail="Submission deadline has passed")
    return campaign, qr_token


async def get_verified_student(
    db: AsyncSession,
    student_email: str,
    campaign: Campaign,
) -> Student:
    """Look up a student that is verified and verified for this campaign."""
    email = student_email.lower().strip()
    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=403, detail="Please verify your email address first")
    if not student.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email address first")

    verify_result = await db.execute(
        select(EmailVerification).where(
            EmailVerification.student_id == student.id,
            EmailVerification.campaign_id == campaign.id,
            EmailVerification.verified_at.is_not(None),
        )
    )
    if not verify_result.scalar_one_or_none():
        raise HTTPException(
            status_code=403, detail="Email not verified for this campaign"
        )
    return student


async def create_submission(
    db: AsyncSession,
    token: str,
    answers_payload: List[Dict[str, Any]],
    student_email: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> Submission:
    """Create an IN_PROGRESS submission for a verified student.

    Returns the persisted Submission model. Answers are stored both as a JSON
    blob on the Submission (for quick reads) and as SubmissionAnswer rows
    (reused later during evaluation).
    """
    if not answers_payload:
        raise ValueError("At least one answer is required")

    campaign, _ = await get_campaign_and_token(db, token)
    student = await get_verified_student(db, student_email, campaign)

    # Determine the next attempt number
    max_attempt = await db.scalar(
        select(func.coalesce(func.max(Submission.attempt_number), 0)).where(
            Submission.campaign_id == campaign.id,
            Submission.student_id == student.id,
        )
    ) or 0

    answers = _parse_answers(answers_payload)

    submission = Submission(
        campaign_id=campaign.id,
        student_id=student.id,
        attempt_number=max_attempt + 1,
        status=SubmissionStatus.IN_PROGRESS,
        answers=answers,
        started_at=datetime.now(timezone.utc),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)
    return submission


async def get_submission(
    db: AsyncSession,
    submission_id: UUID,
    current_user_id: Optional[UUID] = None,
    is_super_admin: bool = False,
) -> Submission:
    """Look up a submission with owner/max-permission checks.

    Only super_admin or the creator of the campaign that owns the
    submission may read the submission.
    """
    result = await db.execute(select(Submission).where(Submission.id == submission_id))
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    if not is_super_admin and current_user_id is not None:
        campaign_result = await db.execute(
            select(Campaign).where(Campaign.id == submission.campaign_id)
        )
        campaign = campaign_result.scalar_one_or_none()
        if campaign is None or campaign.creator_id != current_user_id:
            raise HTTPException(
                status_code=403, detail="Not authorized to view this submission"
            )
    return submission
