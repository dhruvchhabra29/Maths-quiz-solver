"""
ThemeMath Backend - AI Configuration API Routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.core.config import get_settings
from app.services.ai.orchestrator import AIOrchestrator
from app.core.database import get_db
from app.core.permissions import CurrentUser, Permission, get_current_user, require_permission
from app.core.security import decrypt_secret, encrypt_secret, mask_secret
from app.models import AIRequest, AIProvider, AIRequestStatus, SystemSetting
from app.schemas import (
    AIProviderConfig,
    AIConfigRequest,
    AIConfigResponse,
    AITestRequest,
    AITestResponse,
    AIUsageStats,
)

router = APIRouter()
settings = get_settings()


@router.get("/config", response_model=AIConfigResponse, summary="Get AI configuration")
async def get_ai_config(
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_AI_PROVIDERS)),
    db: AsyncSession = Depends(get_db),
):
    """Get current AI provider configuration."""
    # Get settings from database
    openrouter_key_raw = await db.scalar(
        select(SystemSetting.value).where(SystemSetting.key == "openrouter_api_key")
    )
    anthropic_key_raw = await db.scalar(
        select(SystemSetting.value).where(SystemSetting.key == "anthropic_api_key")
    )
    openrouter_key = decrypt_secret(openrouter_key_raw) if openrouter_key_raw else None
    anthropic_key = decrypt_secret(anthropic_key_raw) if anthropic_key_raw else None

    openrouter_model = await db.scalar(
        select(SystemSetting.value).where(SystemSetting.key == "openrouter_model")
    ) or settings.OPENROUTER_MODEL

    anthropic_model = await db.scalar(
        select(SystemSetting.value).where(SystemSetting.key == "anthropic_model")
    ) or settings.ANTHROPIC_MODEL

    primary_provider = await db.scalar(
        select(SystemSetting.value).where(SystemSetting.key == "ai_primary_provider")
    ) or settings.AI_PRIMARY_PROVIDER

    fallback_provider = await db.scalar(
        select(SystemSetting.value).where(SystemSetting.key == "ai_fallback_provider")
    ) or settings.AI_FALLBACK_PROVIDER

    enable_fallback = await db.scalar(
        select(SystemSetting.value).where(SystemSetting.key == "ai_enable_fallback")
    ) or str(settings.AI_ENABLE_FALLBACK).lower()

    return AIConfigResponse(
        primary_provider=AIProvider(primary_provider),
        fallback_provider=AIProvider(fallback_provider),
        enable_fallback=enable_fallback == "true",
        openrouter=AIProviderConfig(
            provider=AIProvider.OPENROUTER,
            enabled=bool(openrouter_key),
            api_key=mask_secret(openrouter_key) if openrouter_key else None,
            model=openrouter_model,
            base_url=settings.OPENROUTER_BASE_URL,
            timeout=settings.OPENROUTER_TIMEOUT,
            max_retries=settings.OPENROUTER_MAX_RETRIES,
            status="unknown",  # TODO: test connection
        ),
        anthropic=AIProviderConfig(
            provider=AIProvider.ANTHROPIC,
            enabled=bool(anthropic_key),
            api_key=mask_secret(anthropic_key) if anthropic_key else None,
            model=anthropic_model,
            base_url=settings.ANTHROPIC_BASE_URL,
            timeout=settings.ANTHROPIC_TIMEOUT,
            max_retries=settings.ANTHROPIC_MAX_RETRIES,
            status="unknown",  # TODO: test connection
        ),
        request_timeout=settings.AI_REQUEST_TIMEOUT,
        max_tokens=settings.AI_MAX_TOKENS,
        temperature=settings.AI_TEMPERATURE,
    )


@router.patch("/config", response_model=AIConfigResponse, summary="Update AI configuration")
async def update_ai_config(
    config: AIConfigRequest,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_AI_PROVIDERS)),
    db: AsyncSession = Depends(get_db),
):
    """Update AI provider configuration."""
    # Update OpenRouter settings
    if config.openrouter:
        if config.openrouter.api_key and not config.openrouter.api_key.startswith("***"):
            await upsert_setting(db, "openrouter_api_key", encrypt_secret(config.openrouter.api_key))
        if config.openrouter.model:
            await upsert_setting(db, "openrouter_model", config.openrouter.model)
        if config.openrouter.enabled is not None:
            await upsert_setting(db, "openrouter_enabled", str(config.openrouter.enabled).lower())

    # Update Anthropic settings
    if config.anthropic:
        if config.anthropic.api_key and not config.anthropic.api_key.startswith("***"):
            await upsert_setting(db, "anthropic_api_key", encrypt_secret(config.anthropic.api_key))
        if config.anthropic.model:
            await upsert_setting(db, "anthropic_model", config.anthropic.model)
        if config.anthropic.enabled is not None:
            await upsert_setting(db, "anthropic_enabled", str(config.anthropic.enabled).lower())

    # Update general settings
    await upsert_setting(db, "ai_primary_provider", config.primary_provider.value)
    await upsert_setting(db, "ai_fallback_provider", config.fallback_provider.value)
    await upsert_setting(db, "ai_enable_fallback", str(config.enable_fallback).lower())

    await db.commit()

    return await get_ai_config(current_user, db)


@router.post("/test", response_model=AITestResponse, summary="Test AI provider connection")
async def test_ai_provider(
    request: AITestRequest,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_AI_PROVIDERS)),
    db: AsyncSession = Depends(get_db),
):
    """Test the AI provider connection (OpenRouter primary, Anthropic fallback)."""
    orchestrator = AIOrchestrator(db)
    result = await orchestrator.test_provider(AIProvider(request.provider), request.model)

    return AITestResponse(
        success=result["success"],
        provider=AIProvider(result["provider"]),
        model=result.get("model", request.model or ""),
        response_time_ms=result.get("response_time_ms", 0),
        error=result.get("error"),
        test_response=None,
    )


@router.get("/usage", response_model=list[AIUsageStats], summary="Get AI usage statistics")
async def get_ai_usage(
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_AI_PROVIDERS)),
    db: AsyncSession = Depends(get_db),
):
    """Get AI usage statistics."""
    result = await db.execute(
        select(
            AIRequest.provider,
            AIRequest.model,
            func.count(AIRequest.id).label("total_requests"),
            func.sum(func.cast(AIRequest.status == AIRequestStatus.COMPLETED, int)).label("successful_requests"),
            func.sum(func.cast(AIRequest.status == AIRequestStatus.FAILED, int)).label("failed_requests"),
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
        stats.append(AIUsageStats(
            provider=row.provider,
            model=row.model,
            total_requests=row.total_requests or 0,
            successful_requests=row.successful_requests or 0,
            failed_requests=row.failed_requests or 0,
            fallback_activations=row.fallback_activations or 0,
            total_tokens=row.total_tokens or 0,
            estimated_cost=float(row.estimated_cost or 0),
            avg_response_time_ms=float(row.avg_response_time_ms or 0),
        ))

    return stats


@router.get("/requests", summary="Get AI request history")
async def get_ai_requests(
    page: int = 1,
    page_size: int = 20,
    provider: AIProvider | None = None,
    status_filter: AIRequestStatus | None = None,
    current_user: CurrentUser = Depends(require_permission(Permission.MANAGE_AI_PROVIDERS)),
    db: AsyncSession = Depends(get_db),
):
    """Get AI request history with pagination."""
    query = select(AIRequest).order_by(AIRequest.created_at.desc())

    if provider:
        query = query.where(AIRequest.provider == provider)
    if status_filter:
        query = query.where(AIRequest.status == status_filter)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Paginate (cap page_size)
    page = max(1, page)
    page_size = min(max(1, page_size), 100)
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    requests = result.scalars().all()

    return {
        "requests": [
            {
                "id": str(r.id),
                "user_id": str(r.user_id) if r.user_id else None,
                "campaign_id": str(r.campaign_id) if r.campaign_id else None,
                "provider": r.provider.value if r.provider else None,
                "model": r.model,
                "request_type": r.request_type,
                "status": r.status.value if r.status else None,
                "total_tokens": r.total_tokens,
                "estimated_cost": r.estimated_cost,
                "fallback_used": r.fallback_used,
                "request_duration_ms": r.request_duration_ms,
                "created_at": r.created_at,
            }
            for r in requests
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


async def upsert_setting(db: AsyncSession, key: str, value: str):
    """Upsert a system setting."""
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()

    if setting:
        setting.value = value
        setting.updated_at = func.now()
    else:
        setting = SystemSetting(key=key, value=value, value_type="string", is_public=False)
        db.add(setting)