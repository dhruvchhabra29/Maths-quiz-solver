"""
ThemeMath Backend - Submissions API Routes
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID
from datetime import datetime, timezone

from app.core.database import get_db
from app.core.permissions import (
    CurrentUser,
    Permission,
    get_current_user,
    get_verified_student_token_payload,
    require_permission,
)
from app.models import (
    Submission,
    SubmissionStatus,
    SubmissionAnswer,
    Question,
    QuestionStatus,
    Campaign,
    CampaignStatus,
    Student,
    QRToken,
)
from app.schemas import (
    SubmissionCreate,
    SubmissionResponse,
    SubmissionAnswerResponse,
    SubmissionListResponse,
    SubmissionFilter,
    SubmissionAnswerRequest,
    PaginationParams,
)
from app.services.submission_service import create_submission

router = APIRouter()


@router.post("", response_model=SubmissionResponse, status_code=status.HTTP_201_CREATED, summary="Submit answers")
async def submit_answers(
    submission_data: SubmissionCreate,
    request: Request,
    student_payload: dict = Depends(get_verified_student_token_payload),
    db: AsyncSession = Depends(get_db),
):
    """Submit student answers for a campaign.

    Requires a verified student session token; binds submission to the
    authenticated student identity and validates QR token, campaign, and deadline.
    """
    session_email = str(student_payload["email"]).lower().strip()
    if submission_data.email and submission_data.email.lower().strip() != session_email:
        raise HTTPException(status_code=403, detail="Email does not match verified session")

    # Validate QR token + campaign + deadline (delegated)
    submission = await create_submission(
        db,
        token=submission_data.campaign_token,
        answers_payload=[
            {"question_id": str(answer.question_id), "answer": answer.answer}
            for answer in submission_data.answers
        ],
        student_email=session_email,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        time_taken_seconds=submission_data.time_taken_seconds,
        expected_campaign_id=student_payload.get("campaign_id"),
    )

    campaign_title = await db.scalar(
        select(Campaign.title).where(Campaign.id == submission.campaign_id)
    ) or ""

    return SubmissionResponse(
        id=submission.id,
        campaign_id=submission.campaign_id,
        campaign_title=campaign_title,
        student_id=submission.student_id,
        attempt_number=submission.attempt_number,
        status=submission.status,
        score=None,
        max_score=None,
        percentage=None,
        submitted_at=submission.submitted_at,
        evaluated_at=None,
        time_taken_seconds=submission_data.time_taken_seconds,
        answers=[],
    )


@router.get("/campaign/{campaign_id}", response_model=SubmissionListResponse, summary="List submissions for campaign (admin)")
async def list_submissions(
    campaign_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[SubmissionStatus] = Query(None, alias="status"),
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_SUBMISSIONS)),
    db: AsyncSession = Depends(get_db),
):
    """List all submissions for a campaign (admin only)."""
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    query = (
        select(Submission, Student.email, Student.display_name)
        .join(Student, Submission.student_id == Student.id)
        .where(Submission.campaign_id == campaign_id)
    )

    if status_filter:
        query = query.where(Submission.status == status_filter)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Apply pagination
    query = query.order_by(Submission.submitted_at.desc().nullslast())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    rows = result.all()

    submissions = []
    for submission, email, display_name in rows:
        # Get answers detail
        answers_result = await db.execute(
            select(SubmissionAnswer, Question.question_number, Question.question_text, Question.marks)
            .join(Question, SubmissionAnswer.question_id == Question.id)
            .where(SubmissionAnswer.submission_id == submission.id)
            .order_by(Question.question_number)
        )
        answers_rows = answers_result.all()

        answers = []
        for ans, q_num, q_text, q_marks in answers_rows:
            answers.append(SubmissionAnswerResponse(
                id=ans.id,
                question_id=ans.question_id,
                question_number=q_num,
                question_text=q_text,
                answer=ans.answer,
                is_correct=ans.is_correct,
                marks_awarded=ans.marks_awarded,
                max_marks=ans.max_marks,
                evaluation_details=ans.evaluation_details,
            ))

        submissions.append(SubmissionResponse(
            id=submission.id,
            campaign_id=submission.campaign_id,
            campaign_title=campaign.title,
            student_id=submission.student_id,
            attempt_number=submission.attempt_number,
            status=submission.status,
            score=submission.score,
            max_score=submission.max_score,
            percentage=submission.percentage,
            submitted_at=submission.submitted_at,
            evaluated_at=submission.evaluated_at,
            time_taken_seconds=submission.time_taken_seconds,
            answers=answers,
        ))

    return SubmissionListResponse(
        submissions=submissions,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{submission_id}", response_model=SubmissionResponse, summary="Get submission by ID")
async def get_submission(
    submission_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_SUBMISSIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Get a submission by ID."""
    result = await db.execute(
        select(Submission, Campaign, Student.email, Student.display_name)
        .join(Campaign, Submission.campaign_id == Campaign.id)
        .join(Student, Submission.student_id == Student.id)
        .where(Submission.id == submission_id)
    )
    row = result.first()

    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")

    submission, campaign, email, display_name = row

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Get answers detail
    answers_result = await db.execute(
        select(SubmissionAnswer, Question.question_number, Question.question_text, Question.marks)
        .join(Question, SubmissionAnswer.question_id == Question.id)
        .where(SubmissionAnswer.submission_id == submission.id)
        .order_by(Question.question_number)
    )
    answers_rows = answers_result.all()

    answers = []
    for ans, q_num, q_text, q_marks in answers_rows:
        answers.append(SubmissionAnswerResponse(
            id=ans.id,
            question_id=ans.question_id,
            question_number=q_num,
            question_text=q_text,
            answer=ans.answer,
            is_correct=ans.is_correct,
            marks_awarded=ans.marks_awarded,
            max_marks=ans.max_marks,
            evaluation_details=ans.evaluation_details,
        ))

    return SubmissionResponse(
        id=submission.id,
        campaign_id=submission.campaign_id,
        campaign_title=campaign.title,
        student_id=submission.student_id,
        attempt_number=submission.attempt_number,
        status=submission.status,
        score=submission.score,
        max_score=submission.max_score,
        percentage=submission.percentage,
        submitted_at=submission.submitted_at,
        evaluated_at=submission.evaluated_at,
        time_taken_seconds=submission.time_taken_seconds,
        answers=answers,
    )


@router.post("/{submission_id}/evaluate", response_model=SubmissionResponse, summary="Evaluate submission")
async def evaluate_submission(
    submission_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_SUBMISSIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Evaluate a submission. Implementation in services/answer_evaluator.py"""
    raise HTTPException(status_code=501, detail="Not implemented - see services/answer_evaluator.py")


@router.get("/student/me", response_model=List[SubmissionResponse], summary="Get my submissions")
async def get_my_submissions(
    student_payload: dict = Depends(get_verified_student_token_payload),
    db: AsyncSession = Depends(get_db),
):
    """Get submissions for the currently authenticated student session."""
    email = str(student_payload["email"]).lower().strip()

    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()

    if not student or not student.is_verified:
        raise HTTPException(status_code=403, detail="Verified student not found")

    result = await db.execute(
        select(Submission, Campaign.title)
        .join(Campaign, Submission.campaign_id == Campaign.id)
        .where(Submission.student_id == student.id)
        .order_by(Submission.submitted_at.desc().nullslast())
    )
    rows = result.all()

    submissions = []
    for submission, campaign_title in rows:
        # Get answers detail
        answers_result = await db.execute(
            select(SubmissionAnswer, Question.question_number, Question.question_text, Question.marks)
            .join(Question, SubmissionAnswer.question_id == Question.id)
            .where(SubmissionAnswer.submission_id == submission.id)
            .order_by(Question.question_number)
        )
        answers_rows = answers_result.all()

        answers = []
        for ans, q_num, q_text, q_marks in answers_rows:
            answers.append(SubmissionAnswerResponse(
                id=ans.id,
                question_id=ans.question_id,
                question_number=q_num,
                question_text=q_text,
                answer=ans.answer,
                is_correct=ans.is_correct,
                marks_awarded=ans.marks_awarded,
                max_marks=ans.max_marks,
                evaluation_details=ans.evaluation_details,
            ))

        # Students must not receive evaluator internals, which include the
        # correct answer used for comparison.
        for ans_response in answers:
            ans_response.evaluation_details = None

        submissions.append(SubmissionResponse(
            id=submission.id,
            campaign_id=submission.campaign_id,
            campaign_title=campaign_title,
            student_id=submission.student_id,
            attempt_number=submission.attempt_number,
            status=submission.status,
            score=submission.score,
            max_score=submission.max_score,
            percentage=submission.percentage,
            submitted_at=submission.submitted_at,
            evaluated_at=submission.evaluated_at,
            time_taken_seconds=submission.time_taken_seconds,
            answers=answers,
        ))

    return submissions