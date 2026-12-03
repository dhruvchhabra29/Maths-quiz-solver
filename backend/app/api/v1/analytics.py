"""
ThemeMath Backend - Analytics API Routes
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from uuid import UUID
from datetime import datetime, timezone, timedelta

from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.models import (
    Campaign,
    CampaignStatus,
    Question,
    QuestionStatus,
    Submission,
    SubmissionStatus,
    Student,
    AIRequest,
    AIProvider,
    Theme,
    SubmissionAnswer,
)
from app.schemas import (
    OverviewAnalytics,
    CampaignAnalytics,
    LeaderboardResponse,
    LeaderboardEntry,
)

router = APIRouter()


@router.get("/overview", response_model=OverviewAnalytics, summary="Get overview analytics")
async def get_overview_analytics(
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_ANALYTICS)),
    db: AsyncSession = Depends(get_db),
):
    """Get overview analytics for dashboard (scoped to creator unless super_admin)."""
    is_super_admin = current_user.role.value == "super_admin"
    creator_uuid = UUID(current_user.id)
    campaign_filter = [] if is_super_admin else [Campaign.creator_id == creator_uuid]
    owned_campaign_ids = select(Campaign.id).where(*campaign_filter)

    # Total campaigns
    total_campaigns = await db.scalar(
        select(func.count(Campaign.id)).where(*campaign_filter)
    ) or 0
    active_campaigns = await db.scalar(
        select(func.count(Campaign.id)).where(
            *campaign_filter, Campaign.status == CampaignStatus.PUBLISHED
        )
    ) or 0

    # Total questions
    total_questions = await db.scalar(
        select(func.count(Question.id)).where(Question.campaign_id.in_(owned_campaign_ids))
    ) or 0

    # Total students
    if is_super_admin:
        total_students = await db.scalar(
            select(func.count(Student.id)).where(Student.is_verified == True)
        ) or 0
    else:
        total_students = await db.scalar(
            select(func.count(func.distinct(Submission.student_id))).where(
                Submission.campaign_id.in_(owned_campaign_ids)
            )
        ) or 0

    # Total submissions
    total_submissions = await db.scalar(
        select(func.count(Submission.id)).where(Submission.campaign_id.in_(owned_campaign_ids))
    ) or 0

    # Average score
    avg_score_result = await db.execute(
        select(func.avg(Submission.percentage)).where(
            Submission.campaign_id.in_(owned_campaign_ids),
            Submission.status == SubmissionStatus.EVALUATED,
        )
    )
    average_score = float(avg_score_result.scalar() or 0.0)

    # Completion rate
    completion_rate = (total_submissions / total_students * 100) if total_students > 0 else 0.0

    # Daily submissions (last 30 days)
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    daily_subs_result = await db.execute(
        select(
            func.date(Submission.submitted_at).label("date"),
            func.count(Submission.id).label("count")
        )
        .where(
            Submission.campaign_id.in_(owned_campaign_ids),
            Submission.submitted_at >= thirty_days_ago,
            Submission.status == SubmissionStatus.SUBMITTED,
        )
        .group_by(func.date(Submission.submitted_at))
        .order_by(func.date(Submission.submitted_at))
    )
    daily_submissions = [
        {"date": str(row.date), "count": row.count}
        for row in daily_subs_result.all()
    ]

    # Theme popularity
    theme_result = await db.execute(
        select(Campaign.theme, func.count(Campaign.id).label("count"))
        .where(*campaign_filter)
        .group_by(Campaign.theme)
        .order_by(func.count(Campaign.id).desc())
        .limit(10)
    )
    theme_popularity = [
        {"theme": row.theme, "count": row.count}
        for row in theme_result.all()
    ]

    # Difficulty distribution
    diff_result = await db.execute(
        select(Campaign.difficulty_level, func.count(Campaign.id).label("count"))
        .where(*campaign_filter)
        .group_by(Campaign.difficulty_level)
        .order_by(Campaign.difficulty_level)
    )
    difficulty_distribution = [
        {"difficulty": row.difficulty_level, "count": row.count}
        for row in diff_result.all()
    ]

    # Score distribution
    score_result = await db.execute(
        select(
            func.floor(Submission.percentage / 10) * 10,  # Group by 10% brackets
            func.count(Submission.id)
        )
        .where(
            Submission.campaign_id.in_(owned_campaign_ids),
            Submission.status == SubmissionStatus.EVALUATED,
        )
        .group_by(func.floor(Submission.percentage / 10))
        .order_by(func.floor(Submission.percentage / 10))
    )
    score_distribution = [
        {"score_range": f"{int(row[0])}-{int(row[0])+9}", "count": row[1]}
        for row in score_result.all()
    ]

    return OverviewAnalytics(
        total_campaigns=total_campaigns,
        active_campaigns=active_campaigns,
        total_questions=total_questions,
        total_students=total_students,
        total_submissions=total_submissions,
        average_score=round(average_score, 2),
        completion_rate=round(completion_rate, 2),
        daily_submissions=daily_submissions,
        theme_popularity=theme_popularity,
        difficulty_distribution=difficulty_distribution,
        score_distribution=score_distribution,
    )


@router.get("/campaign/{campaign_id}", response_model=CampaignAnalytics, summary="Get campaign analytics")
async def get_campaign_analytics(
    campaign_id: UUID,
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_ANALYTICS)),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed analytics for a specific campaign."""
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Participation stats
    total_participants = await db.scalar(
        select(func.count(Submission.id)).where(Submission.campaign_id == campaign_id)
    ) or 0

    unique_students = await db.scalar(
        select(func.count(func.distinct(Submission.student_id))).where(Submission.campaign_id == campaign_id)
    ) or 0

    completed_submissions = await db.scalar(
        select(func.count(Submission.id)).where(
            Submission.campaign_id == campaign_id,
            Submission.status == SubmissionStatus.EVALUATED
        )
    ) or 0

    completion_rate = (completed_submissions / total_participants * 100) if total_participants > 0 else 0.0

    # Score stats
    score_stats = await db.execute(
        select(
            func.avg(Submission.percentage),
            func.max(Submission.percentage),
            func.min(Submission.percentage)
        )
        .where(
            Submission.campaign_id == campaign_id,
            Submission.status == SubmissionStatus.EVALUATED
        )
    )
    avg_score, max_score, min_score = score_stats.first() or (0, 0, 0)

    # Score distribution
    score_dist_result = await db.execute(
        select(
            func.floor(Submission.percentage / 10) * 10,
            func.count(Submission.id)
        )
        .where(
            Submission.campaign_id == campaign_id,
            Submission.status == SubmissionStatus.EVALUATED
        )
        .group_by(func.floor(Submission.percentage / 10))
        .order_by(func.floor(Submission.percentage / 10))
    )
    score_distribution = {
        f"{int(row[0])}-{int(row[0])+9}": row[1]
        for row in score_dist_result.all()
    }

    # Question-wise correctness
    questions_result = await db.execute(
        select(Question).where(
            Question.campaign_id == campaign_id,
            Question.status == QuestionStatus.APPROVED
        ).order_by(Question.question_number)
    )
    questions = questions_result.scalars().all()

    question_correctness = []
    for q in questions:
        correct_count = await db.scalar(
            select(func.count(SubmissionAnswer.id)).where(
                SubmissionAnswer.question_id == q.id,
                SubmissionAnswer.is_correct == True
            )
        ) or 0

        total_attempts = await db.scalar(
            select(func.count(SubmissionAnswer.id)).where(
                SubmissionAnswer.question_id == q.id
            )
        ) or 0

        correctness_rate = (correct_count / total_attempts * 100) if total_attempts > 0 else 0.0

        question_correctness.append({
            "question_number": q.question_number,
            "question_text": q.question_text[:100] + "..." if len(q.question_text) > 100 else q.question_text,
            "total_attempts": total_attempts,
            "correct_count": correct_count,
            "correctness_rate": round(correctness_rate, 2),
            "difficulty": q.difficulty,
            "category": q.category,
        })

    # Category-wise performance
    cat_result = await db.execute(
        select(
            Question.category,
            func.avg(SubmissionAnswer.marks_awarded * 100.0 / SubmissionAnswer.max_marks),
            func.count(SubmissionAnswer.id)
        )
        .join(SubmissionAnswer, Question.id == SubmissionAnswer.question_id)
        .where(Question.campaign_id == campaign_id)
        .group_by(Question.category)
    )
    category_performance = [
        {"category": row[0], "avg_percentage": round(float(row[1] or 0), 2), "total_attempts": row[2]}
        for row in cat_result.all()
    ]

    # Difficulty-wise performance
    diff_result = await db.execute(
        select(
            Question.difficulty,
            func.avg(SubmissionAnswer.marks_awarded * 100.0 / SubmissionAnswer.max_marks),
            func.count(SubmissionAnswer.id)
        )
        .join(SubmissionAnswer, Question.id == SubmissionAnswer.question_id)
        .where(Question.campaign_id == campaign_id)
        .group_by(Question.difficulty)
        .order_by(Question.difficulty)
    )
    difficulty_performance = [
        {"difficulty": row[0], "avg_percentage": round(float(row[1] or 0), 2), "total_attempts": row[2]}
        for row in diff_result.all()
    ]

    # Daily submissions
    daily_subs_result = await db.execute(
        select(
            func.date(Submission.submitted_at).label("date"),
            func.count(Submission.id).label("count")
        )
        .where(
            Submission.campaign_id == campaign_id,
            Submission.submitted_at.is_not(None)
        )
        .group_by(func.date(Submission.submitted_at))
        .order_by(func.date(Submission.submitted_at))
    )
    daily_submissions = [
        {"date": str(row.date), "count": row.count}
        for row in daily_subs_result.all()
    ]

    return CampaignAnalytics(
        campaign_id=campaign.id,
        campaign_title=campaign.title,
        total_participants=total_participants,
        unique_students=unique_students,
        completion_rate=round(completion_rate, 2),
        average_score=round(float(avg_score or 0), 2),
        highest_score=int(max_score or 0),
        lowest_score=int(min_score or 0),
        score_distribution=score_distribution,
        question_correctness=question_correctness,
        category_performance=category_performance,
        difficulty_performance=difficulty_performance,
        daily_submissions=daily_submissions,
    )


@router.get("/campaign/{campaign_id}/leaderboard", response_model=LeaderboardResponse, summary="Get campaign leaderboard")
async def get_leaderboard(
    campaign_id: UUID,
    limit: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_permission(Permission.VIEW_LEADERBOARD)),
    db: AsyncSession = Depends(get_db),
):
    """Get leaderboard for a campaign."""
    campaign_result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    campaign = campaign_result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if current_user.role.value != "super_admin" and campaign.creator_id != UUID(current_user.id):
        raise HTTPException(status_code=403, detail="Not authorized")

    # Get best submission per student
    subquery = (
        select(
            Submission.student_id,
            func.max(Submission.score).label("best_score"),
            func.min(Submission.submitted_at).label("first_submission")
        )
        .where(
            Submission.campaign_id == campaign_id,
            Submission.status == SubmissionStatus.EVALUATED
        )
        .group_by(Submission.student_id)
        .subquery()
    )

    result = await db.execute(
        select(
            subquery.c.student_id,
            subquery.c.best_score,
            subquery.c.first_submission,
            Student.display_name,
            Student.email
        )
        .join(Student, subquery.c.student_id == Student.id)
        .order_by(subquery.c.best_score.desc(), subquery.c.first_submission.asc())
        .limit(limit)
    )
    rows = result.all()

    entries = []
    for rank, row in enumerate(rows, 1):
        # Get max possible score for campaign
        max_score_result = await db.execute(
            select(func.sum(Question.marks)).where(
                Question.campaign_id == campaign_id,
                Question.status == QuestionStatus.APPROVED
            )
        )
        max_score = max_score_result.scalar() or 0

        entries.append(LeaderboardEntry(
            rank=rank,
            student_id=row.student_id,
            display_name=row.display_name or row.email.split("@")[0],
            score=int(row.best_score or 0),
            max_score=max_score,
            percentage=round((row.best_score or 0) / max_score * 100, 2) if max_score > 0 else 0,
            completion_time_seconds=None,  # TODO: calculate from submission
            submitted_at=row.first_submission,
        ))

    return LeaderboardResponse(
        campaign_id=campaign.id,
        campaign_title=campaign.title,
        entries=entries,
    )


@router.get("/ai-usage", summary="Get AI usage statistics")
async def get_ai_usage_stats(
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_AI_PROVIDERS)),
    db: AsyncSession = Depends(get_db),
):
    """Get AI provider usage statistics."""
    result = await db.execute(
        select(
            AIRequest.provider,
            AIRequest.model,
            func.count(AIRequest.id).label("total_requests"),
            func.sum(func.cast(AIRequest.status == "completed", int)).label("successful_requests"),
            func.sum(func.cast(AIRequest.status == "failed", int)).label("failed_requests"),
            func.sum(func.cast(AIRequest.fallback_used == True, int)).label("fallback_activations"),
            func.sum(AIRequest.total_tokens).label("total_tokens"),
            func.sum(AIRequest.estimated_cost).label("estimated_cost"),
            func.avg(AIRequest.request_duration_ms).label("avg_response_time_ms")
        )
        .group_by(AIRequest.provider, AIRequest.model)
    )
    rows = result.all()

    stats = []
    for row in rows:
        stats.append({
            "provider": row.provider.value,
            "model": row.model,
            "total_requests": row.total_requests or 0,
            "successful_requests": row.successful_requests or 0,
            "failed_requests": row.failed_requests or 0,
            "fallback_activations": row.fallback_activations or 0,
            "total_tokens": row.total_tokens or 0,
            "estimated_cost": float(row.estimated_cost or 0),
            "avg_response_time_ms": float(row.avg_response_time_ms or 0),
        })

    return {"providers": stats}