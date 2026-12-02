"""
ThemeMath Backend - AI Orchestrator with Fallback Logic
"""
import json
import time
import logging
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from uuid import UUID

from app.core.config import get_settings
from app.models import AIProvider, AIRequest, AIRequestStatus, Campaign
from app.services.ai.base import BaseAIProvider, AIResponse, GenerationRequest
from app.services.ai.openrouter import OpenRouterProvider
from app.services.ai.anthropic import AnthropicProvider
from app.schemas import ValidationResult

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class GenerationResult:
    """Result of question generation."""
    questions: List[Dict[str, Any]]
    provider_used: AIProvider
    model_used: str
    validation_results: List[ValidationResult]
    ai_request_id: UUID


class AIOrchestrator:
    """Orchestrates AI providers with fallback logic."""

    def __init__(self, db_session):
        self.db = db_session
        self.openrouter_provider: Optional[OpenRouterProvider] = None
        self.anthropic_provider: Optional[AnthropicProvider] = None
        self._initialize_providers()

    def _initialize_providers(self):
        """Initialize providers from settings/database."""
        # Get OpenRouter config
        openrouter_key = settings.OPENROUTER_API_KEY
        openrouter_model = settings.OPENROUTER_MODEL

        if openrouter_key:
            self.openrouter_provider = OpenRouterProvider(
                api_key=openrouter_key,
                model=openrouter_model,
                base_url=settings.OPENROUTER_BASE_URL,
                timeout=settings.OPENROUTER_TIMEOUT,
                max_retries=settings.OPENROUTER_MAX_RETRIES,
            )

        # Get Anthropic config
        anthropic_key = settings.ANTHROPIC_API_KEY
        anthropic_model = settings.ANTHROPIC_MODEL

        if anthropic_key:
            self.anthropic_provider = AnthropicProvider(
                api_key=anthropic_key,
                model=anthropic_model,
                base_url=settings.ANTHROPIC_BASE_URL,
                timeout=settings.ANTHROPIC_TIMEOUT,
                max_retries=settings.ANTHROPIC_MAX_RETRIES,
            )

    def get_primary_provider(self) -> Optional[BaseAIProvider]:
        """Get the configured primary provider."""
        primary = settings.AI_PRIMARY_PROVIDER
        if primary == "openrouter":
            return self.openrouter_provider
        elif primary == "anthropic":
            return self.anthropic_provider
        return None

    def get_fallback_provider(self) -> Optional[BaseAIProvider]:
        """Get the configured fallback provider."""
        fallback = settings.AI_FALLBACK_PROVIDER
        if fallback == "openrouter":
            return self.openrouter_provider
        elif fallback == "anthropic":
            return self.anthropic_provider
        return None

    async def generate_questions(
        self,
        request: GenerationRequest,
        user_id: UUID,
        campaign_id: Optional[UUID] = None,
    ) -> GenerationResult:
        """Generate questions with fallback logic."""
        # Create AI request record
        ai_request = AIRequest(
            user_id=user_id,
            campaign_id=campaign_id,
            provider=settings.AI_PRIMARY_PROVIDER,
            model=settings.OPENROUTER_MODEL if settings.AI_PRIMARY_PROVIDER == "openrouter" else settings.ANTHROPIC_MODEL,
            request_type="generate_questions",
            prompt_hash=self._hash_prompt(request),
            status=AIRequestStatus.PROCESSING,
        )
        self.db.add(ai_request)
        await self.db.flush()

        primary_provider = self.get_primary_provider()
        fallback_provider = self.get_fallback_provider() if settings.AI_ENABLE_FALLBACK else None

        providers_to_try = []
        if primary_provider:
            providers_to_try.append(("primary", primary_provider))
        if fallback_provider and fallback_provider != primary_provider:
            providers_to_try.append(("fallback", fallback_provider))

        if not providers_to_try:
            ai_request.status = AIRequestStatus.FAILED
            ai_request.error_message = "No AI providers configured"
            await self.db.commit()
            raise Exception("No AI providers configured")

        last_error = None
        fallback_used = False

        for provider_type, provider in providers_to_try:
            try:
                logger.info(f"Attempting question generation with {provider_type} provider: {provider.provider_type.value}")

                ai_request.provider = provider.provider_type
                ai_request.model = provider.model

                response = await provider.generate_questions(request)

                # Parse and validate response
                questions_data = self._parse_ai_response(response.content)

                # Validate questions mathematically
                from app.services.math_validator import MathValidator
                validator = MathValidator()
                validation_results = []
                for i, q in enumerate(questions_data):
                    val_result = validator.validate_question(q)
                    validation_results.append(val_result)

                # Update AI request
                ai_request.status = AIRequestStatus.COMPLETED
                ai_request.prompt_tokens = response.prompt_tokens
                ai_request.completion_tokens = response.completion_tokens
                ai_request.total_tokens = response.total_tokens
                ai_request.estimated_cost = response.estimated_cost
                ai_request.request_duration_ms = response.request_duration_ms
                ai_request.fallback_used = fallback_used
                ai_request.fallback_provider = fallback_provider.provider_type if fallback_used else None
                ai_request.response_data = {
                    "questions": questions_data,
                    "validation_results": [vr.model_dump() for vr in validation_results],
                }
                await self.db.commit()

                return GenerationResult(
                    questions=questions_data,
                    provider_used=provider.provider_type,
                    model_used=provider.model,
                    validation_results=validation_results,
                    ai_request_id=ai_request.id,
                )

            except Exception as e:
                last_error = e
                logger.warning(f"{provider_type} provider failed: {e}")

                if provider_type == "primary" and fallback_provider:
                    fallback_used = True
                    continue
                else:
                    break

        # All providers failed
        ai_request.status = AIRequestStatus.FAILED
        ai_request.error_message = str(last_error)
        ai_request.fallback_used = fallback_used
        await self.db.commit()

        raise Exception(f"All AI providers failed. Last error: {last_error}")

    def _parse_ai_response(self, content: str) -> List[Dict[str, Any]]:
        """Parse and validate AI response JSON."""
        try:
            data = json.loads(content)
            questions = data.get("questions", [])

            # Validate each question has required fields
            required_fields = [
                "question_number", "category", "difficulty", "question_type",
                "question", "correct_answer", "answer_type", "solution_steps",
                "explanation", "marks"
            ]

            for q in questions:
                for field in required_fields:
                    if field not in q:
                        raise ValueError(f"Missing required field: {field}")

            return questions

        except json.JSONDecodeError as e:
            # Try to extract JSON from markdown code blocks
            if "```json" in content:
                try:
                    json_str = content.split("```json")[1].split("```")[0].strip()
                    return self._parse_ai_response(json_str)
                except Exception:
                    pass
            raise ValueError(f"Invalid JSON response: {e}")

    def _hash_prompt(self, request: GenerationRequest) -> str:
        """Create a hash of the generation prompt for logging."""
        import hashlib
        prompt_str = f"{request.campaign_title}{request.theme}{request.number_of_questions}{request.difficulty_level}"
        return hashlib.sha256(prompt_str.encode()).hexdigest()[:64]

    async def test_provider(self, provider_type: AIProvider, model: Optional[str] = None) -> Dict[str, Any]:
        """Test a specific provider."""
        provider = None
        if provider_type == AIProvider.OPENROUTER:
            provider = self.openrouter_provider
        elif provider_type == AIProvider.ANTHROPIC:
            provider = self.anthropic_provider

        if not provider:
            return {"success": False, "error": "Provider not configured"}

        if model:
            provider.model = model

        try:
            start = time.time()
            success = await provider.test_connection()
            duration = int((time.time() - start) * 1000)

            return {
                "success": success,
                "provider": provider_type.value,
                "model": provider.model,
                "response_time_ms": duration,
            }
        except Exception as e:
            return {
                "success": False,
                "provider": provider_type.value,
                "model": provider.model,
                "error": str(e),
            }