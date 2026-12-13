"""
ThemeMath Backend - Campaigns API Routes
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.models import Campaign, CampaignStatus, Question, QuestionStatus, CampaignVersion, Poster, QRToken
from app.schemas import (
    CampaignCreate,
    CampaignUpdate,
    CampaignResponse,
    CampaignListResponse,
    CampaignStats,
    CampaignVersionResponse,
    CampaignVersionDetail,
    PaginationParams,
)

router = APIRouter()


@router.post("", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED, summary="Create campaign")
async def create_campaign(
    campaign_data: CampaignCreate,
    current_user: CurrentUser = Depends(require_permission(Permission.CREATE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Create a new campaign."""
    campaign = Campaign(
        **campaign_data.model_dump(),
        creator_id=UUID(current_user.id),
        status=CampaignStatus.DRAFT,
    )
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse.model_validate(campaign)


@router.get("", response_model=CampaignListResponse, summary="List campaigns")
async def list_campaigns(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[CampaignStatus] = Query(None, alias="status"),
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """List campaigns with pagination and filtering."""
    query = select(Campaign)

    # Filter by status if provided
    if status_filter:
        query = query.where(Campaign.status == status_filter)

    # Non-super-admin users only see their own campaigns
    if current_user.role.value != "super_admin":
        query = query.where(Campaign.creator_id == UUID(current_user.id))

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Apply pagination
    query = query.order_by(Campaign.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    campaigns = result.scalars().all()

    # Add computed fields
    campaign_responses = []
    for c in campaigns:
        # Count questions
        q_count = await db.scalar(
            select(func.count(Question.id)).where(Question.campaign_id == c.id)
        ) or 0

        # Count approved questions
        approved_count = await db.scalar(
            select(func.count(Question.id)).where(
                Question.campaign_id == c.id,
                Question.status == QuestionStatus.APPROVED,
            )
        ) or 0

        # Count submissions
        from app.models import Submission
        sub_count = await db.scalar(
            select(func.count(Submission.id)).where(Submission.campaign_id == c.id)
        ) or 0

        resp = CampaignResponse.model_validate(c)
        resp.questions_count = q_count
        resp.approved_questions_count = approved_count
        resp.submissions_count = sub_count
        campaign_responses.append(resp)

    return CampaignListResponse(
        campaigns=campaign_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/stats", response_model=CampaignStats, summary="Get campaign statistics")
async def get_campaign_stats(
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_ANALYTICS)),
    db: AsyncSession = Depends(get_db),
):
    """Get overall campaign statistics."""
    from app.models import Question, Submission, Student

    total_campaigns = await db.scalar(select(func.count(Campaign.id))) or 0
    active_campaigns = await db.scalar(
        select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.PUBLISHED)
    ) or 0
    draft_campaigns = await db.scalar(
        select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.DRAFT)
    ) or 0
    total_questions = await db.scalar(select(func.count(Question.id))) or 0
    total_students = await db.scalar(select(func.count(Student.id)).where(Student.is_verified == True)) or 0
    total_submissions = await db.scalar(select(func.count(Submission.id))) or 0

    # Average score
    avg_score_result = await db.execute(
        select(func.avg(Submission.percentage)).where(Submission.status == "evaluated")
    )
    average_score = avg_score_result.scalar() or 0.0

    # Completion rate
    if total_students > 0:
        completion_rate = (total_submissions / total_students) * 100
    else:
        completion_rate = 0.0

    return CampaignStats(
        total_campaigns=total_campaigns,
        active_campaigns=active_campaigns,
        draft_campaigns=draft_campaigns,
        total_questions_generated=total_questions,
        total_verified_participants=total_students,
        total_submissions=total_submissions,
        average_score=round(average_score, 2),
        overall_completion_rate=round(completion_rate, 2),
    )


@router.get("/{campaign_id}", response_model=CampaignResponse, summary="Get campaign by ID")
async def get_campaign(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Get a campaign by ID."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Check permissions
    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to view this campaign")

    # Add computed fields
    q_count = await db.scalar(
        select(func.count(Question.id)).where(Question.campaign_id == campaign_id)
    ) or 0

    approved_count = await db.scalar(
        select(func.count(Question.id)).where(
            Question.campaign_id == campaign_id,
            Question.status == QuestionStatus.APPROVED,
        )
    ) or 0

    from app.models import Submission
    sub_count = await db.scalar(
        select(func.count(Submission.id)).where(Submission.campaign_id == campaign_id)
    ) or 0

    resp = CampaignResponse.model_validate(campaign)
    resp.questions_count = q_count
    resp.approved_questions_count = approved_count
    resp.submissions_count = sub_count

    return resp


@router.patch("/{campaign_id}", response_model=CampaignResponse, summary="Update campaign")
async def update_campaign(
    campaign_id: UUID,
    campaign_data: CampaignUpdate,
    current_user: CurrentUser = Depends(require_permission(Permission.EDIT_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Update a campaign."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Check permissions
    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to edit this campaign")

    # Prevent editing published campaigns (except status changes)
    if campaign.status == CampaignStatus.PUBLISHED:
        update_data = campaign_data.model_dump(exclude_unset=True)
        if "status" not in update_data:
            raise HTTPException(
                status_code=400,
                detail="Cannot edit published campaign. Change status first.",
            )

    update_data = campaign_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(campaign, field, value)

    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse.model_validate(campaign)


@router.post("/{campaign_id}/publish", response_model=CampaignResponse, summary="Publish campaign")
async def publish_campaign(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.PUBLISH_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Publish a campaign and create an immutable version snapshot."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status not in [CampaignStatus.APPROVED, CampaignStatus.DRAFT, CampaignStatus.REVIEW]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot publish campaign with status {campaign.status}",
        )

    # Check if campaign has approved questions
    approved_count = await db.scalar(
        select(func.count(Question.id)).where(
            Question.campaign_id == campaign_id,
            Question.status == QuestionStatus.APPROVED,
        )
    ) or 0

    if approved_count == 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot publish campaign without approved questions",
        )

    # Get next version number
    latest_version = await db.scalar(
        select(func.max(CampaignVersion.version_number)).where(CampaignVersion.campaign_id == campaign_id)
    ) or 0
    next_version = latest_version + 1

    # Build questions snapshot
    questions_result = await db.execute(
        select(Question)
        .where(Question.campaign_id == campaign_id, Question.status == QuestionStatus.APPROVED)
        .order_by(Question.question_number)
    )
    questions = questions_result.scalars().all()

    questions_snapshot = []
    for q in questions:
        questions_snapshot.append({
            "id": str(q.id),
            "question_number": q.question_number,
            "category": q.category,
            "difficulty": q.difficulty,
            "question_type": q.question_type.value,
            "question_text": q.question_text,
            "question_data": q.question_data,
            "correct_answer": q.correct_answer,
            "answer_type": q.answer_type.value,
            "solution_steps": q.solution_steps,
            "explanation": q.explanation,
            "marks": q.marks,
            "puzzle_category": q.puzzle_category.value if q.puzzle_category else None,
            "puzzle_difficulty": q.puzzle_difficulty.value if q.puzzle_difficulty else None,
            "puzzle_state": q.puzzle_state,
            "puzzle_solution": q.puzzle_solution,
        })

    # Build posters snapshot
    posters_result = await db.execute(select(Poster).where(Poster.campaign_id == campaign_id))
    posters = posters_result.scalars().all()

    posters_snapshot = []
    for p in posters:
        posters_snapshot.append({
            "id": str(p.id),
            "title": p.title,
            "mode": p.mode.value,
            "template_id": str(p.template_id) if p.template_id else None,
            "color_palette": p.color_palette,
            "typography": p.typography,
            "background": p.background,
            "decorative_elements": p.decorative_elements,
            "illustration_style": p.illustration_style,
            "question_arrangement": p.question_arrangement,
            "qr_placement": p.qr_placement,
            "institutional_branding": p.institutional_branding,
            "footer_text": p.footer_text,
            "print_size": p.print_size.value,
            "custom_width_mm": p.custom_width_mm,
            "custom_height_mm": p.custom_height_mm,
            "latex_source": p.latex_source,
            "pdf_path": p.pdf_path,
            "png_path": p.png_path,
        })

    # Get QR token snapshot
    qr_token_snapshot = None
    if campaign.qr_token:
        qr_token_snapshot = campaign.qr_token.token

    # Create CampaignVersion snapshot
    version = CampaignVersion(
        campaign_id=campaign_id,
        version_number=next_version,
        title=campaign.title,
        description=campaign.description,
        theme=campaign.theme,
        theme_context=campaign.theme_context,
        mathematics_categories=campaign.mathematics_categories,
        target_grade=campaign.target_grade,
        language=campaign.language,
        number_of_questions=campaign.number_of_questions,
        difficulty_level=campaign.difficulty_level,
        mixed_difficulty=campaign.mixed_difficulty,
        duration_minutes=campaign.duration_minutes,
        submission_deadline=campaign.submission_deadline,
        marks_per_question=campaign.marks_per_question,
        instructions=campaign.instructions,
        min_marks=campaign.min_marks,
        max_marks=campaign.max_marks,
        question_types=campaign.question_types,
        negative_marking=campaign.negative_marking,
        calculator_allowed=campaign.calculator_allowed,
        hints_enabled=campaign.hints_enabled,
        explanations_enabled=campaign.explanations_enabled,
        random_question_order=campaign.random_question_order,
        random_answer_order=campaign.random_answer_order,
        resubmission_allowed=campaign.resubmission_allowed,
        max_resubmissions=campaign.max_resubmissions,
        questions_snapshot=questions_snapshot,
        posters_snapshot=posters_snapshot,
        qr_token_snapshot=qr_token_snapshot,
        created_by=UUID(current_user.id),
    )
    db.add(version)

    # Update campaign status
    campaign.status = CampaignStatus.PUBLISHED
    campaign.published_at = func.now()

    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse.model_validate(campaign)


@router.post("/{campaign_id}/close", response_model=CampaignResponse, summary="Close campaign")
async def close_campaign(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.CLOSE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Close a published campaign."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status != CampaignStatus.PUBLISHED:
        raise HTTPException(
            status_code=400,
            detail=f"Only published campaigns can be closed. Current status: {campaign.status}",
        )

    campaign.status = CampaignStatus.CLOSED
    campaign.closed_at = func.now()
    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse.model_validate(campaign)


@router.post("/{campaign_id}/archive", response_model=CampaignResponse, summary="Archive campaign")
async def archive_campaign(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.ARCHIVE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Archive a campaign."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    campaign.status = CampaignStatus.ARCHIVED
    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse.model_validate(campaign)


@router.post("/{campaign_id}/duplicate", response_model=CampaignResponse, summary="Duplicate campaign")
async def duplicate_campaign(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.DUPLICATE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Duplicate a campaign as a new draft."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Create new campaign with same data but as draft
    new_campaign = Campaign(
        title=f"{campaign.title} (Copy)",
        description=campaign.description,
        theme=campaign.theme,
        theme_context=campaign.theme_context,
        mathematics_categories=campaign.mathematics_categories,
        target_grade=campaign.target_grade,
        language=campaign.language,
        number_of_questions=campaign.number_of_questions,
        difficulty_level=campaign.difficulty_level,
        mixed_difficulty=campaign.mixed_difficulty,
        duration_minutes=campaign.duration_minutes,
        submission_deadline=campaign.submission_deadline,
        marks_per_question=campaign.marks_per_question,
        instructions=campaign.instructions,
        min_marks=campaign.min_marks,
        max_marks=campaign.max_marks,
        question_types=campaign.question_types,
        negative_marking=campaign.negative_marking,
        calculator_allowed=campaign.calculator_allowed,
        hints_enabled=campaign.hints_enabled,
        explanations_enabled=campaign.explanations_enabled,
        random_question_order=campaign.random_question_order,
        random_answer_order=campaign.random_answer_order,
        resubmission_allowed=campaign.resubmission_allowed,
        max_resubmissions=campaign.max_resubmissions,
        status=CampaignStatus.DRAFT,
        creator_id=UUID(current_user.id),
    )
    db.add(new_campaign)
    await db.commit()
    await db.refresh(new_campaign)

    return CampaignResponse.model_validate(new_campaign)


@router.delete("/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete campaign")
async def delete_campaign(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.DELETE_CAMPAIGN)),
    db: AsyncSession = Depends(get_db),
):
    """Delete a campaign (only draft campaigns)."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status not in [CampaignStatus.DRAFT, CampaignStatus.ARCHIVED]:
        raise HTTPException(
            status_code=400,
            detail="Only draft or archived campaigns can be deleted",
        )

    await db.delete(campaign)
    await db.commit()


# =============================================================================
# Campaign Version Endpoints
# =============================================================================

@router.get("/{campaign_id}/versions", response_model=List[CampaignVersionResponse], summary="List campaign versions")
async def list_campaign_versions(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_CAMPAIGN_VERSIONS)),
    db: AsyncSession = Depends(get_db),
):
    """List all versions for a campaign."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to view this campaign")

    result = await db.execute(
        select(CampaignVersion)
        .where(CampaignVersion.campaign_id == campaign_id)
        .order_by(CampaignVersion.version_number.desc())
    )
    versions = result.scalars().all()

    return [CampaignVersionResponse.model_validate(v) for v in versions]


@router.get("/{campaign_id}/versions/{version_number}", response_model=CampaignVersionDetail, summary="Get campaign version detail")
async def get_campaign_version(
    campaign_id: UUID,
    version_number: int,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_CAMPAIGN_VERSIONS)),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed snapshot of a specific campaign version."""
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized to view this campaign")

    result = await db.execute(
        select(CampaignVersion).where(
            CampaignVersion.campaign_id == campaign_id,
            CampaignVersion.version_number == version_number,
        )
    )
    version = result.scalar_one_or_none()

    if not version:
        raise HTTPException(status_code=404, detail="Version not found")

    # Check if this is the current version
    latest_version_result = await db.execute(
        select(func.max(CampaignVersion.version_number)).where(CampaignVersion.campaign_id == campaign_id)
    )
    latest_version = latest_version_result.scalar() or 0
    is_current = (version.version_number == latest_version)

    response = CampaignVersionDetail.model_validate(version)
    response.is_current = is_current

    return response