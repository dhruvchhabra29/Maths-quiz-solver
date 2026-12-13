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
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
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
    EmailVerification,
    ManualGrade,
)
from app.schemas import (
    SubmissionCreate,
    SubmissionResponse,
    SubmissionAnswerResponse,
    SubmissionListResponse,
    SubmissionFilter,
    SubmissionAnswerRequest,
    PaginationParams,
    ManualGradeCreate,
    ManualGradeUpdate,
    ManualGradeResponse,
)
from app.services.answer_evaluator import AnswerEvaluator

router = APIRouter()


@router.post("", response_model=SubmissionResponse, status_code=status.HTTP_201_CREATED, summary="Submit answers")
async def submit_answers(
    submission_data: SubmissionCreate,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Submit student answers for a campaign."""
    # Validate QR token
    qr_result = await db.execute(
        select(QRToken, Campaign)
        .join(Campaign, QRToken.campaign_id == Campaign.id)
        .where(QRToken.token == submission_data.campaign_token)
    )
    qr_row = qr_result.first()

    if not qr_row:
        raise HTTPException(status_code=404, detail="Invalid campaign token")

    qr_token, campaign = qr_row

    if not qr_token.is_active or campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(status_code=403, detail="Campaign not accepting submissions")

    # Check deadline
    if campaign.submission_deadline and campaign.submission_deadline < func.now():
        raise HTTPException(status_code=403, detail="Submission deadline has passed")

    # Get student email from submission data or cookie
    email = getattr(submission_data, 'email', None)
    if not email:
        email = http_request.cookies.get("thememath_student_email")
    if not email:
        raise HTTPException(
            status_code=400,
            detail="Student email is required for submission",
        )

    email = email.lower().strip()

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

    # Check for existing submission (resubmission logic)
    existing = await db.execute(
        select(Submission).where(
            Submission.student_id == student.id,
            Submission.campaign_id == campaign.id,
        ).order_by(Submission.attempt_number.desc())
    )
    existing_sub = existing.scalar_one_or_none()

    attempt_number = 1
    if existing_sub:
        if not campaign.resubmission_allowed:
            raise HTTPException(
                status_code=400,
                detail="Resubmission is not allowed for this campaign",
            )
        attempt_number = existing_sub.attempt_number + 1
        if campaign.max_resubmissions > 0 and attempt_number > campaign.max_resubmissions:
            raise HTTPException(
                status_code=400,
                detail="Maximum resubmissions exceeded",
            )

    # Create submission
    submission = Submission(
        campaign_id=campaign.id,
        student_id=student.id,
        attempt_number=attempt_number,
        status=SubmissionStatus.SUBMITTED,
        ip_address=http_request.client.host if http_request.client else None,
        user_agent=http_request.headers.get("user-agent"),
        time_taken_seconds=submission_data.time_taken_seconds,
        answers={ans.question_id: ans.answer for ans in submission_data.answers},
    )
    db.add(submission)
    await db.flush()

    # Add submission answers
    for ans_data in submission_data.answers:
        answer = SubmissionAnswer(
            submission_id=submission.id,
            question_id=ans_data.question_id,
            answer=ans_data.answer,
            max_marks=0,  # Will be set during evaluation
        )
        db.add(answer)

    await db.commit()

    # Evaluate the submission
    evaluator = AnswerEvaluator()

    # Load questions for evaluation
    questions_result = await db.execute(
        select(Question).where(
            Question.campaign_id == campaign.id,
            Question.status == QuestionStatus.APPROVED,
        )
    )
    questions = questions_result.scalars().all()

    # Load submission answers with question details
    answers_result = await db.execute(
        select(SubmissionAnswer, Question)
        .join(Question, SubmissionAnswer.question_id == Question.id)
        .where(SubmissionAnswer.submission_id == submission.id)
    )
    answer_rows = answers_result.all()

    # Set max_marks on answers
    question_map = {q.id: q for q in questions}
    for ans, question in answer_rows:
        if question:
            ans.max_marks = question.marks

    await db.commit()

    # Evaluate
    eval_result = evaluator.evaluate_submission(
        submission=submission,
        questions=questions,
        negative_marking=campaign.negative_marking,
    )

    # Update submission with scores
    submission.score = eval_result.total_score
    submission.max_score = eval_result.max_score
    submission.percentage = eval_result.percentage
    submission.status = SubmissionStatus.EVALUATED
    submission.evaluated_at = datetime.now(timezone.utc)

    # Update individual answers
    for ans_result in eval_result.answer_results:
        ans_result_db = await db.execute(
            select(SubmissionAnswer).where(
                SubmissionAnswer.submission_id == submission.id,
                SubmissionAnswer.question_id == ans_result.question_id,
            )
        )
        ans_db = ans_result_db.scalar_one_or_none()
        if ans_db:
            ans_db.is_correct = ans_result.is_correct
            ans_db.marks_awarded = ans_result.marks_awarded
            ans_db.evaluation_details = ans_result.evaluation_details
            ans_db.evaluated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(submission)

    # Build answers response
    answers_response = []
    for ans_result in eval_result.answer_results:
        question = question_map.get(ans_result.question_id)
        answers_response.append(SubmissionAnswerResponse(
            id=UUID(int=0),
            question_id=ans_result.question_id,
            question_number=question.question_number if question else 0,
            question_text=question.question_text if question else "",
            answer="",
            is_correct=ans_result.is_correct,
            marks_awarded=ans_result.marks_awarded,
            max_marks=ans_result.max_marks,
            evaluation_details=ans_result.evaluation_details,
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
        answers=answers_response,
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
    """Evaluate a submission."""
    result = await db.execute(
        select(Submission, Campaign)
        .join(Campaign, Submission.campaign_id == Campaign.id)
        .where(Submission.id == submission_id)
    )
    row = result.first()

    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")

    submission, campaign = row

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    if submission.status == SubmissionStatus.EVALUATED:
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
            answers=[],
        )

    # Load questions and answers for evaluation
    evaluator = AnswerEvaluator()

    questions_result = await db.execute(
        select(Question).where(
            Question.campaign_id == campaign.id,
            Question.status == QuestionStatus.APPROVED,
        )
    )
    questions = questions_result.scalars().all()

    answers_result = await db.execute(
        select(SubmissionAnswer, Question)
        .join(Question, SubmissionAnswer.question_id == Question.id)
        .where(SubmissionAnswer.submission_id == submission.id)
    )
    answer_rows = answers_result.all()

    question_map = {q.id: q for q in questions}
    for ans, question in answer_rows:
        if question:
            ans.max_marks = question.marks

    await db.commit()

    eval_result = evaluator.evaluate_submission(
        submission=submission,
        questions=questions,
        negative_marking=campaign.negative_marking,
    )

    submission.score = eval_result.total_score
    submission.max_score = eval_result.max_score
    submission.percentage = eval_result.percentage
    submission.status = SubmissionStatus.EVALUATED
    submission.evaluated_at = datetime.now(timezone.utc)

    for ans_result in eval_result.answer_results:
        ans_result_db = await db.execute(
            select(SubmissionAnswer).where(
                SubmissionAnswer.submission_id == submission.id,
                SubmissionAnswer.question_id == ans_result.question_id,
            )
        )
        ans_db = ans_result_db.scalar_one_or_none()
        if ans_db:
            ans_db.is_correct = ans_result.is_correct
            ans_db.marks_awarded = ans_result.marks_awarded
            ans_db.evaluation_details = ans_result.evaluation_details
            ans_db.evaluated_at = datetime.now(timezone.utc)

    await db.commit()

    # Build answers response
    answers_response = []
    for ans_result in eval_result.answer_results:
        question = question_map.get(ans_result.question_id)
        answers_response.append(SubmissionAnswerResponse(
            id=UUID(int=0),
            question_id=ans_result.question_id,
            question_number=question.question_number if question else 0,
            question_text=question.question_text if question else "",
            answer="",
            is_correct=ans_result.is_correct,
            marks_awarded=ans_result.marks_awarded,
            max_marks=ans_result.max_marks,
            evaluation_details=ans_result.evaluation_details,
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
        answers=answers_response,
    )


@router.get("/student/me", response_model=List[SubmissionResponse], summary="Get my submissions")
async def get_my_submissions(
    email: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get submissions for the current student."""
    email = email.lower().strip()

    student_result = await db.execute(select(Student).where(Student.email == email))
    student = student_result.scalar_one_or_none()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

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


# =============================================================================
# Manual Grade Endpoints
# =============================================================================

@router.post("/{submission_id}/manual-grades", response_model=ManualGradeResponse, status_code=status.HTTP_201_CREATED, summary="Create manual grade override")
async def create_manual_grade(
    submission_id: UUID,
    grade_data: ManualGradeCreate,
    current_user: CurrentUser = Depends(require_permission(Permission.MANUAL_GRADE)),
    db: AsyncSession = Depends(get_db),
):
    """Create a manual grade override for a submission question."""
    # Verify submission exists
    submission_result = await db.execute(
        select(Submission, Campaign)
        .join(Campaign, Submission.campaign_id == Campaign.id)
        .where(Submission.id == submission_id)
    )
    row = submission_result.first()

    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")

    submission, campaign = row

    # Check permissions
    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to grade this submission")

    # Verify question exists and belongs to this campaign
    question_result = await db.execute(
        select(Question).where(
            Question.id == grade_data.question_id,
            Question.campaign_id == campaign.id,
        )
    )
    question = question_result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found or not part of this campaign")

    # Verify the submission answer exists
    answer_result = await db.execute(
        select(SubmissionAnswer).where(
            SubmissionAnswer.submission_id == submission_id,
            SubmissionAnswer.question_id == grade_data.question_id,
        )
    )
    answer = answer_result.scalar_one_or_none()

    if not answer:
        raise HTTPException(status_code=404, detail="Submission answer not found")

    # Check if manual grade already exists
    existing_grade = await db.execute(
        select(ManualGrade).where(
            ManualGrade.submission_id == submission_id,
            ManualGrade.question_id == grade_data.question_id,
        )
    )
    if existing_grade.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Manual grade already exists for this question. Use PATCH to update.")

    # Validate marks don't exceed max
    if grade_data.adjusted_marks > question.marks:
        raise HTTPException(
            status_code=400,
            detail=f"Adjusted marks ({grade_data.adjusted_marks}) cannot exceed question max marks ({question.marks})",
        )

    # Create manual grade
    manual_grade = ManualGrade(
        submission_id=submission_id,
        question_id=grade_data.question_id,
        graded_by=UUID(current_user.id),
        original_marks=grade_data.original_marks,
        adjusted_marks=grade_data.adjusted_marks,
        reason=grade_data.reason,
    )
    db.add(manual_grade)

    # Update the submission answer with new marks
    answer.marks_awarded = grade_data.adjusted_marks
    answer.evaluated_by = UUID(current_user.id)
    answer.evaluated_at = func.now()
    answer.evaluation_details = {
        "manual_override": True,
        "original_marks": grade_data.original_marks,
        "adjusted_marks": grade_data.adjusted_marks,
        "reason": grade_data.reason,
        "graded_by": str(current_user.id),
        "graded_at": datetime.now(timezone.utc).isoformat(),
    }

    # Recalculate submission score
    all_answers_result = await db.execute(
        select(SubmissionAnswer).where(SubmissionAnswer.submission_id == submission_id)
    )
    all_answers = all_answers_result.scalars().all()

    total_score = sum(a.marks_awarded for a in all_answers)
    max_score = sum(a.max_marks for a in all_answers)
    percentage = (total_score / max_score * 100) if max_score > 0 else 0

    submission.score = total_score
    submission.max_score = max_score
    submission.percentage = round(percentage, 2)
    submission.evaluated_at = datetime.now(timezone.utc)
    submission.status = SubmissionStatus.EVALUATED

    await db.commit()
    await db.refresh(manual_grade)

    return ManualGradeResponse.model_validate(manual_grade)


@router.patch("/{submission_id}/manual-grades/{question_id}", response_model=ManualGradeResponse, summary="Update manual grade override")
async def update_manual_grade(
    submission_id: UUID,
    question_id: UUID,
    grade_data: ManualGradeUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.MANUAL_GRADE)),
    db: AsyncSession = Depends(get_db),
):
    """Update an existing manual grade override."""
    # Verify submission exists
    submission_result = await db.execute(
        select(Submission, Campaign)
        .join(Campaign, Submission.campaign_id == Campaign.id)
        .where(Submission.id == submission_id)
    )
    row = submission_result.first()

    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")

    submission, campaign = row

    # Check permissions
    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to grade this submission")

    # Verify question exists
    question_result = await db.execute(
        select(Question).where(
            Question.id == question_id,
            Question.campaign_id == campaign.id,
        )
    )
    question = question_result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found or not part of this campaign")

    # Get existing manual grade
    grade_result = await db.execute(
        select(ManualGrade).where(
            ManualGrade.submission_id == submission_id,
            ManualGrade.question_id == question_id,
        )
    )
    manual_grade = grade_result.scalar_one_or_none()

    if not manual_grade:
        raise HTTPException(status_code=404, detail="Manual grade not found")

    # Update fields
    update_data = grade_data.model_dump(exclude_unset=True)

    if "adjusted_marks" in update_data:
        if update_data["adjusted_marks"] > question.marks:
            raise HTTPException(
                status_code=400,
                detail=f"Adjusted marks ({update_data['adjusted_marks']}) cannot exceed question max marks ({question.marks})",
            )
        manual_grade.adjusted_marks = update_data["adjusted_marks"]

    if "reason" in update_data:
        manual_grade.reason = update_data["reason"]

    manual_grade.updated_at = func.now()

    # Update the submission answer
    answer_result = await db.execute(
        select(SubmissionAnswer).where(
            SubmissionAnswer.submission_id == submission_id,
            SubmissionAnswer.question_id == question_id,
        )
    )
    answer = answer_result.scalar_one_or_none()

    if answer:
        answer.marks_awarded = manual_grade.adjusted_marks
        answer.evaluated_by = UUID(current_user.id)
        answer.evaluated_at = func.now()
        answer.evaluation_details = {
            "manual_override": True,
            "original_marks": manual_grade.original_marks,
            "adjusted_marks": manual_grade.adjusted_marks,
            "reason": manual_grade.reason,
            "graded_by": str(current_user.id),
            "graded_at": datetime.now(timezone.utc).isoformat(),
        }

    # Recalculate submission score
    all_answers_result = await db.execute(
        select(SubmissionAnswer).where(SubmissionAnswer.submission_id == submission_id)
    )
    all_answers = all_answers_result.scalars().all()

    total_score = sum(a.marks_awarded for a in all_answers)
    max_score = sum(a.max_marks for a in all_answers)
    percentage = (total_score / max_score * 100) if max_score > 0 else 0

    submission.score = total_score
    submission.max_score = max_score
    submission.percentage = round(percentage, 2)
    submission.evaluated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(manual_grade)

    return ManualGradeResponse.model_validate(manual_grade)


@router.get("/{submission_id}/manual-grades", response_model=List[ManualGradeResponse], summary="List manual grades for submission")
async def list_manual_grades(
    submission_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_SUBMISSIONS)),
    db: AsyncSession = Depends(get_db),
):
    """List all manual grade overrides for a submission."""
    # Verify submission exists
    submission_result = await db.execute(
        select(Submission, Campaign)
        .join(Campaign, Submission.campaign_id == Campaign.id)
        .where(Submission.id == submission_id)
    )
    row = submission_result.first()

    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")

    submission, campaign = row

    # Check permissions
    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to view this submission")

    # Get manual grades
    result = await db.execute(
        select(ManualGrade).where(ManualGrade.submission_id == submission_id)
    )
    grades = result.scalars().all()

    return [ManualGradeResponse.model_validate(g) for g in grades]


@router.delete("/{submission_id}/manual-grades/{question_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete manual grade override")
async def delete_manual_grade(
    submission_id: UUID,
    question_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.MANUAL_GRADE)),
    db: AsyncSession = Depends(get_db),
):
    """Delete a manual grade override, reverting to auto-evaluated marks."""
    # Verify submission exists
    submission_result = await db.execute(
        select(Submission, Campaign)
        .join(Campaign, Submission.campaign_id == Campaign.id)
        .where(Submission.id == submission_id)
    )
    row = submission_result.first()

    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")

    submission, campaign = row

    # Check permissions
    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to grade this submission")

    # Get existing manual grade
    grade_result = await db.execute(
        select(ManualGrade).where(
            ManualGrade.submission_id == submission_id,
            ManualGrade.question_id == question_id,
        )
    )
    manual_grade = grade_result.scalar_one_or_none()

    if not manual_grade:
        raise HTTPException(status_code=404, detail="Manual grade not found")

    # Store original marks for reversion
    original_marks = manual_grade.original_marks

    # Delete manual grade
    await db.delete(manual_grade)

    # Revert submission answer to original marks
    answer_result = await db.execute(
        select(SubmissionAnswer).where(
            SubmissionAnswer.submission_id == submission_id,
            SubmissionAnswer.question_id == question_id,
        )
    )
    answer = answer_result.scalar_one_or_none()

    if answer:
        # We need to re-evaluate to get the original auto-evaluated marks
        # For now, revert to original_marks from the manual grade record
        answer.marks_awarded = original_marks
        answer.evaluated_by = None
        answer.evaluated_at = func.now()
        answer.evaluation_details = None

    # Recalculate submission score
    all_answers_result = await db.execute(
        select(SubmissionAnswer).where(SubmissionAnswer.submission_id == submission_id)
    )
    all_answers = all_answers_result.scalars().all()

    total_score = sum(a.marks_awarded for a in all_answers)
    max_score = sum(a.max_marks for a in all_answers)
    percentage = (total_score / max_score * 100) if max_score > 0 else 0

    submission.score = total_score
    submission.max_score = max_score
    submission.percentage = round(percentage, 2)
    submission.evaluated_at = datetime.now(timezone.utc)

    await db.commit()