"""
ThemeMath Backend - Anthropic Claude AI Provider
"""
import time
from typing import Any, Dict, List, Optional
import anthropic

from app.services.ai.base import BaseAIProvider, AIResponse, GenerationRequest
from app.models import AIProvider


class AnthropicProvider(BaseAIProvider):
    """Anthropic Claude AI provider implementation."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-5-sonnet-20241022",
        base_url: str = "https://api.anthropic.com",
        timeout: int = 60,
        max_retries: int = 3,
    ):
        super().__init__(api_key, model, base_url, timeout, max_retries)
        self.client = anthropic.AsyncAnthropic(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
        )

    @property
    def provider_type(self) -> AIProvider:
        return AIProvider.ANTHROPIC

    async def generate_questions(self, request: GenerationRequest) -> AIResponse:
        """Generate questions using Anthropic Claude."""
        start_time = time.time()

        system_prompt = self._build_system_prompt(request)

        if request.regenerate_question_numbers:
            system_prompt = self._build_regeneration_prompt(request, request.regenerate_question_numbers)

        try:
            response = await self.client.messages.create(
                model=self.model,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": "Generate the questions now. Return ONLY valid JSON."}
                ],
                temperature=0.7,
                max_tokens=4096,
            )

            request_duration_ms = int((time.time() - start_time) * 1000)

            content = response.content[0].text if response.content else "{}"
            prompt_tokens = response.usage.input_tokens if response.usage else 0
            completion_tokens = response.usage.output_tokens if response.usage else 0
            total_tokens = prompt_tokens + completion_tokens

            estimated_cost = self._estimate_cost(prompt_tokens, completion_tokens)

            return AIResponse(
                content=content,
                model=self.model,
                provider=AIProvider.ANTHROPIC,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                estimated_cost=estimated_cost,
                request_duration_ms=request_duration_ms,
                raw_response=response.model_dump() if hasattr(response, 'model_dump') else None,
            )

        except Exception as e:
            request_duration_ms = int((time.time() - start_time) * 1000)
            raise Exception(f"Anthropic API error: {str(e)}")

    async def test_connection(self) -> bool:
        """Test Anthropic connection."""
        try:
            response = await self.client.messages.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10,
            )
            return True
        except Exception:
            return False

    def _estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """Estimate cost based on model pricing."""
        # Pricing per 1M tokens (as of 2024)
        pricing = {
            "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
            "claude-3-5-haiku-20241022": {"input": 0.25, "output": 1.25},
            "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
            "claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0},
            "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
        }

        model_pricing = pricing.get(self.model, {"input": 3.0, "output": 15.0})
        input_cost = (prompt_tokens / 1_000_000) * model_pricing["input"]
        output_cost = (completion_tokens / 1_000_000) * model_pricing["output"]
        return round(input_cost + output_cost, 6)


class AnthropicProviderSync:
    """Synchronous wrapper for Anthropic provider."""

    def __init__(self, provider: AnthropicProvider):
        self.provider = provider

    def generate_questions(self, request: GenerationRequest) -> AIResponse:
        """Synchronous version for background tasks."""
        import asyncio
        return asyncio.run(self.provider.generate_questions(request))

    def test_connection(self) -> bool:
        """Synchronous version for background tasks."""
        import asyncio
        return asyncio.run(self.provider.test_connection())