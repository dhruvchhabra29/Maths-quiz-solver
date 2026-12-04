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

from app.models import (
    Campaign,
    CampaignStatus,
    EmailVerification,
    QRToken,
    Question,
    QuestionStatus,
    Student,
    Submission,
    SubmissionAnswer,
    SubmissionStatus,
)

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
    if qr_token.expires_at and qr_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=403, detail="Campaign access expired")
    if campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=403, detail="Campaign not published")
    if campaign.submission_deadline and campaign.submission_deadline < datetime.now(timezone.utc):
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
        ).limit(1)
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
    time_taken_seconds: Optional[int] = None,
    expected_campaign_id: Optional[str] = None,
) -> Submission:
    """Create an IN_PROGRESS submission for a verified student.

    Returns the persisted Submission model. Answers are stored both as a JSON
    blob on the Submission (for quick reads) and as SubmissionAnswer rows
    (reused later during evaluation).
    """
    if not answers_payload:
        raise HTTPException(status_code=400, detail="At least one answer is required")

    campaign, _ = await get_campaign_and_token(db, token)
    if expected_campaign_id and str(campaign.id) != str(expected_campaign_id):
        raise HTTPException(status_code=403, detail="Verification session not valid for this campaign")
    student = await get_verified_student(db, student_email, campaign)

    # Enforce resubmission limits
    existing_attempts = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.campaign_id == campaign.id,
            Submission.student_id == student.id,
        )
    ) or 0
    if existing_attempts > 0:
        if not campaign.resubmission_allowed:
            raise HTTPException(status_code=403, detail="Resubmissions are not allowed for this campaign")
        if existing_attempts >= 1 + (campaign.max_resubmissions or 0):
            raise HTTPException(status_code=403, detail="Maximum resubmission attempts reached")

    # Determine the next attempt number
    max_attempt = await db.scalar(
        select(func.coalesce(func.max(Submission.attempt_number), 0)).where(
            Submission.campaign_id == campaign.id,
            Submission.student_id == student.id,
        )
    ) or 0

    try:
        answers = _parse_answers(answers_payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Verify all submitted question_ids belong to this campaign and are approved
    try:
        question_uuids = [UUID(qid) for qid in answers.keys()]
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid question_id format")

    questions_result = await db.execute(
        select(Question).where(
            Question.campaign_id == campaign.id,
            Question.status == QuestionStatus.APPROVED,
            Question.id.in_(question_uuids),
        )
    )
    approved_questions = {str(q.id): q for q in questions_result.scalars().all()}
    if len(approved_questions) != len(question_uuids):
        raise HTTPException(status_code=400, detail="One or more questions do not belong to this campaign or are not approved")

    # Total marks come from every approved question, not just the ones the
    # student chose to answer. Otherwise a student could submit one trivial
    # answer and have a 100% score computed against a one-question total.
    campaign_max_score = await db.scalar(
        select(func.coalesce(func.sum(Question.marks), 0)).where(
            Question.campaign_id == campaign.id,
            Question.status == QuestionStatus.APPROVED,
        )
    ) or 0

    now = datetime.now(timezone.utc)
    submission = Submission(
        campaign_id=campaign.id,
        student_id=student.id,
        attempt_number=max_attempt + 1,
        status=SubmissionStatus.IN_PROGRESS,
        answers=answers,
        started_at=now,
        submitted_at=now,
        max_score=campaign_max_score,
        time_taken_seconds=time_taken_seconds,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(submission)
    await db.flush()

    for qid, ans_text in answers.items():
        q = approved_questions[qid]
        db.add(
            SubmissionAnswer(
                submission_id=submission.id,
                question_id=q.id,
                answer=ans_text,
                max_marks=q.marks,
            )
        )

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

    if not is_super_admin:
        # Fail closed: a missing caller identity must never grant access.
        if current_user_id is None:
            raise HTTPException(
                status_code=403, detail="Not authorized to view this submission"
            )
        campaign_result = await db.execute(
            select(Campaign).where(Campaign.id == submission.campaign_id)
        )
        campaign = campaign_result.scalar_one_or_none()
        if campaign is None or campaign.creator_id != current_user_id:
            raise HTTPException(
                status_code=403, detail="Not authorized to view this submission"
            )
    return submission
