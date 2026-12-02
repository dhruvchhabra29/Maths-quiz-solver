"""
ThemeMath Backend - OpenRouter AI Provider
"""
import json
import time
from typing import Any, Dict, List, Optional
import httpx
from openai import AsyncOpenAI

from app.services.ai.base import BaseAIProvider, AIResponse, GenerationRequest
from app.models import AIProvider


class OpenRouterProvider(BaseAIProvider):
    """OpenRouter AI provider implementation."""

    def __init__(
        self,
        api_key: str,
        model: str = "solar-mini4:free",
        base_url: str = "https://openrouter.ai/api/v1",
        timeout: int = 60,
        max_retries: int = 3,
    ):
        super().__init__(api_key, model, base_url, timeout, max_retries)
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
        )

    @property
    def provider_type(self) -> AIProvider:
        return AIProvider.OPENROUTER

    async def generate_questions(self, request: GenerationRequest) -> AIResponse:
        """Generate questions using OpenRouter."""
        start_time = time.time()

        system_prompt = self._build_system_prompt(request)

        if request.regenerate_question_numbers:
            system_prompt = self._build_regeneration_prompt(request, request.regenerate_question_numbers)

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": "Generate the questions now."},
                ],
                temperature=0.7,
                max_tokens=4096,
                response_format={"type": "json_object"},
            )

            request_duration_ms = int((time.time() - start_time) * 1000)

            content = response.choices[0].message.content
            prompt_tokens = response.usage.prompt_tokens if response.usage else 0
            completion_tokens = response.usage.completion_tokens if response.usage else 0
            total_tokens = response.usage.total_tokens if response.usage else 0

            # Estimate cost (OpenRouter pricing varies by model)
            estimated_cost = self._estimate_cost(prompt_tokens, completion_tokens)

            return AIResponse(
                content=content,
                model=self.model,
                provider=AIProvider.OPENROUTER,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                estimated_cost=estimated_cost,
                request_duration_ms=request_duration_ms,
                raw_response=response.model_dump() if hasattr(response, 'model_dump') else None,
            )

        except Exception as e:
            request_duration_ms = int((time.time() - start_time) * 1000)
            raise Exception(f"OpenRouter API error: {str(e)}")

    async def test_connection(self) -> bool:
        """Test OpenRouter connection."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10,
            )
            return True
        except Exception:
            return False

    def _estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """Estimate cost based on model pricing."""
        # Rough estimates for common models (per 1M tokens)
        pricing = {
            "solar-mini4:free": {"input": 0, "output": 0},
            "gpt-4o": {"input": 5.0, "output": 15.0},
            "gpt-4o-mini": {"input": 0.15, "output": 0.6},
            "claude-3-5-sonnet": {"input": 3.0, "output": 15.0},
            "claude-3-haiku": {"input": 0.25, "output": 1.25},
        }

        model_pricing = pricing.get(self.model, {"input": 1.0, "output": 3.0})
        input_cost = (prompt_tokens / 1_000_000) * model_pricing["input"]
        output_cost = (completion_tokens / 1_000_000) * model_pricing["output"]
        return round(input_cost + output_cost, 6)


class OpenRouterProviderSync:
    """Synchronous wrapper for OpenRouter provider."""

    def __init__(self, provider: OpenRouterProvider):
        self.provider = provider

    def generate_questions(self, request: GenerationRequest) -> AIResponse:
        """Synchronous version for background tasks."""
        import asyncio
        return asyncio.run(self.provider.generate_questions(request))

    def test_connection(self) -> bool:
        """Synchronous version for background tasks."""
        import asyncio
        return asyncio.run(self.provider.test_connection())