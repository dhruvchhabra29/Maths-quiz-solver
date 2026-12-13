"""
ThemeMath Backend - Questions API Routes
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.models import Question, QuestionStatus, QuestionType, AnswerType, Campaign, CampaignStatus, QuestionVersion
from app.schemas import (
    QuestionCreate,
    QuestionUpdate,
    QuestionResponse,
    QuestionVersionResponse,
    BulkQuestionAction,
    QuestionGenerationRequest,
    QuestionGenerationResponse,
    ValidationResult,
    MathValidationRequest,
    PaginationParams,
)

router = APIRouter()


@router.get("/campaign/{campaign_id}", response_model=List[QuestionResponse], summary="List questions for campaign")
async def list_questions(
    campaign_id: UUID,
    status_filter: Optional[QuestionStatus] = Query(None, alias="status"),
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_QUESTION_BANK)),
    db: AsyncSession = Depends(get_db),
):
    """List all questions for a campaign."""
    # Verify campaign exists and user has access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    query = select(Question).where(Question.campaign_id == campaign_id)

    if status_filter:
        query = query.where(Question.status == status_filter)

    query = query.order_by(Question.question_number)

    result = await db.execute(query)
    questions = result.scalars().all()

    return [QuestionResponse.model_validate(q) for q in questions]


@router.get("/{question_id}", response_model=QuestionResponse, summary="Get question by ID")
async def get_question(
    question_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_QUESTION_BANK)),
    db: AsyncSession = Depends(get_db),
):
    """Get a question by ID."""
    result = await db.execute(select(Question).where(Question.id == question_id))
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Check campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == question.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    return QuestionResponse.model_validate(question)


@router.post("", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED, summary="Create question manually")
async def create_question(
    question_data: QuestionCreate,
    current_user: CurrentUser = Depends(require_permission(Permission.EDIT_QUESTIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Manually create a question."""
    # Verify campaign exists
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == question_data.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Check question number uniqueness
    existing = await db.execute(
        select(Question).where(
            Question.campaign_id == question_data.campaign_id,
            Question.question_number == question_data.question_number,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Question number already exists")

    question = Question(
        **question_data.model_dump(),
        status=QuestionStatus.PENDING,
    )
    db.add(question)
    await db.commit()
    await db.refresh(question)

    return QuestionResponse.model_validate(question)


@router.patch("/{question_id}", response_model=QuestionResponse, summary="Update question")
async def update_question(
    question_id: UUID,
    question_data: QuestionUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.EDIT_QUESTIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Update a question."""
    result = await db.execute(select(Question).where(Question.id == question_id))
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Check campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == question.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Save version before updating
    version = QuestionVersion(
        question_id=question.id,
        version_number=len(question.versions) + 1,
        question_text=question.question_text,
        question_data=question.question_data,
        correct_answer=question.correct_answer,
        answer_type=question.answer_type,
        solution_steps=question.solution_steps,
        explanation=question.explanation,
        marks=question.marks,
        difficulty=question.difficulty,
        category=question.category,
        changed_by=UUID(current_user.id),
        change_reason="Manual edit",
    )
    db.add(version)

    # Update question
    update_data = question_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(question, field, value)

    # Reset status to pending if content changed
    if any(f in update_data for f in ["question_text", "correct_answer", "solution_steps"]):
        question.status = QuestionStatus.PENDING
        question.validated = False

    await db.commit()
    await db.refresh(question)

    return QuestionResponse.model_validate(question)


@router.post("/{question_id}/approve", response_model=QuestionResponse, summary="Approve question")
async def approve_question(
    question_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.APPROVE_QUESTIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Approve a question."""
    result = await db.execute(select(Question).where(Question.id == question_id))
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Check campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == question.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    if question.status == QuestionStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Question already approved")

    question.status = QuestionStatus.APPROVED
    question.approved_by = UUID(current_user.id)
    question.approved_at = func.now()
    await db.commit()
    await db.refresh(question)

    return QuestionResponse.model_validate(question)


@router.post("/{question_id}/reject", response_model=QuestionResponse, summary="Reject question")
async def reject_question(
    question_id: UUID,
    reason: str = "",
    current_user: CurrentUser = Depends(require_permission(Permission.APPROVE_QUESTIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Reject a question."""
    result = await db.execute(select(Question).where(Question.id == question_id))
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Check campaign access
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == question.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    question.status = QuestionStatus.REJECTED
    question.validation_notes = reason
    await db.commit()
    await db.refresh(question)

    return QuestionResponse.model_validate(question)


@router.post("/bulk-action", response_model=List[QuestionResponse], summary="Bulk action on questions")
async def bulk_question_action(
    action_data: BulkQuestionAction,
    current_user: CurrentUser = Depends(require_permission(Permission.APPROVE_QUESTIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Perform bulk action on multiple questions."""
    if not action_data.question_ids:
        raise HTTPException(status_code=400, detail="No question IDs provided")

    result = await db.execute(
        select(Question).where(Question.id.in_(action_data.question_ids))
    )
    questions = result.scalars().all()

    if len(questions) != len(action_data.question_ids):
        raise HTTPException(status_code=404, detail="Some questions not found")

    # Check campaign access for first question (all should be same campaign)
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == questions[0].campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    for question in questions:
        if action_data.action == "approve":
            question.status = QuestionStatus.APPROVED
            question.approved_by = UUID(current_user.id)
            question.approved_at = func.now()
        elif action_data.action == "reject":
            question.status = QuestionStatus.REJECTED
        elif action_data.action == "regenerate":
            question.status = QuestionStatus.PENDING
            question.validated = False
        elif action_data.action == "delete":
            await db.delete(question)

    await db.commit()

    # Refresh remaining questions
    for question in questions:
        if action_data.action != "delete":
            await db.refresh(question)

    return [QuestionResponse.model_validate(q) for q in questions if q.status != QuestionStatus.REJECTED or action_data.action != "delete"]


@router.get("/{question_id}/versions", response_model=List[QuestionVersionResponse], summary="Get question versions")
async def get_question_versions(
    question_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_QUESTION_BANK)),
    db: AsyncSession = Depends(get_db),
):
    """Get edit history for a question."""
    result = await db.execute(
        select(Question).where(Question.id == question_id)
    )
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    versions_result = await db.execute(
        select(QuestionVersion)
        .where(QuestionVersion.question_id == question_id)
        .order_by(QuestionVersion.version_number.desc())
    )
    versions = versions_result.scalars().all()

    return [QuestionVersionResponse.model_validate(v) for v in versions]


# AI question generation endpoint
@router.post("/generate", response_model=QuestionGenerationResponse, summary="Generate questions via AI")
async def generate_questions(
    request: QuestionGenerationRequest,
    current_user: CurrentUser = Depends(require_permission(Permission.GENERATE_QUESTIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Generate questions using AI."""
    # Get campaign
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == request.campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Import AI orchestrator
    from app.services.ai.orchestrator import AIOrchestrator
    from app.services.ai.base import GenerationRequest

    orchestrator = AIOrchestrator(db)

    gen_request = GenerationRequest(
        campaign_title=campaign.title,
        theme=campaign.theme,
        theme_context=campaign.theme_context,
        mathematics_categories=campaign.mathematics_categories,
        target_grade=campaign.target_grade,
        language=campaign.language,
        number_of_questions=campaign.number_of_questions,
        difficulty_level=campaign.difficulty_level,
        mixed_difficulty=campaign.mixed_difficulty,
        marks_per_question=campaign.marks_per_question,
        instructions=campaign.instructions,
        question_types=campaign.question_types or ["numeric", "multiple_choice"],
        custom_prompt=request.custom_prompt,
        regenerate_question_numbers=request.specific_question_numbers,
    )

    try:
        result = await orchestrator.generate_questions(
            request=gen_request,
            user_id=UUID(current_user.id),
            campaign_id=request.campaign_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")

    # Save questions to database
    from app.models import Question, QuestionStatus
    question_responses = []
    for i, q_data in enumerate(result.questions):
        question = Question(
            campaign_id=request.campaign_id,
            question_number=q_data.get("question_number", i + 1),
            category=q_data.get("category", "General"),
            difficulty=q_data.get("difficulty", campaign.difficulty_level),
            question_type=QuestionType(q_data.get("question_type", "numeric")),
            question_text=q_data.get("question", ""),
            question_data=q_data.get("question_data", {}),
            correct_answer=q_data.get("correct_answer", ""),
            answer_type=AnswerType(q_data.get("answer_type", "integer")),
            solution_steps=q_data.get("solution_steps", []),
            explanation=q_data.get("explanation"),
            marks=q_data.get("marks", campaign.marks_per_question),
            status=QuestionStatus.PENDING,
            generated_by_provider=result.provider_used,
            generated_by_model=result.model_used,
            generation_prompt_hash=orchestrator._hash_prompt(gen_request),
        )
        db.add(question)
        await db.flush()

        question_responses.append(QuestionResponse.model_validate(question))

    await db.commit()

    return QuestionGenerationResponse(
        questions=question_responses,
        ai_request_id=result.ai_request_id,
        provider_used=result.provider_used,
        model_used=result.model_used,
        validation_results=result.validation_results,
    )


@router.post("/validate", response_model=List[ValidationResult], summary="Validate question mathematically")
async def validate_question(
    request: MathValidationRequest,
    current_user: CurrentUser = Depends(require_permission(Permission.GENERATE_QUESTIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Validate a question mathematically."""
    from app.services.math_validator import MathValidator

    validator = MathValidator()

    question_dict = {
        "question_number": 0,
        "category": "validation",
        "difficulty": 5,
        "question_type": "numeric",
        "question": request.question_text,
        "correct_answer": request.correct_answer,
        "answer_type": request.answer_type.value,
        "solution_steps": request.solution_steps,
        "explanation": "",
        "marks": 5,
        "question_data": request.question_data.model_dump() if request.question_data else {},
    }

    result = validator.validate_question(question_dict)

    return [result]


# Import func for timestamps
from sqlalchemy import func