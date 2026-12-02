"""
ThemeMath Backend - AI Provider Base Interface
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from uuid import UUID

from app.models import AIProvider


@dataclass
class AIResponse:
    """Standardized AI response."""
    content: str
    model: str
    provider: AIProvider
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0
    request_duration_ms: int = 0
    raw_response: Optional[Dict[str, Any]] = None


@dataclass
class GenerationRequest:
    """Request for question generation."""
    campaign_title: str
    theme: str
    theme_context: Optional[str]
    mathematics_categories: List[str]
    target_grade: Optional[str]
    language: str
    number_of_questions: int
    difficulty_level: int
    mixed_difficulty: bool
    marks_per_question: int
    instructions: Optional[str]
    question_types: List[str]
    custom_prompt: Optional[str] = None
    regenerate_question_numbers: Optional[List[int]] = None


class BaseAIProvider(ABC):
    """Abstract base class for AI providers."""

    def __init__(self, api_key: str, model: str, base_url: Optional[str] = None, timeout: int = 60, max_retries: int = 3):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries

    @abstractmethod
    async def generate_questions(self, request: GenerationRequest) -> AIResponse:
        """Generate questions based on campaign configuration."""
        pass

    @abstractmethod
    async def test_connection(self) -> bool:
        """Test if the provider is accessible."""
        pass

    @property
    @abstractmethod
    def provider_type(self) -> AIProvider:
        """Return the provider type."""
        pass

    def _build_system_prompt(self, request: GenerationRequest) -> str:
        """Build the system prompt for question generation."""
        categories_str = ", ".join(request.mathematics_categories)
        question_types_str = ", ".join(request.question_types) if request.question_types else "numeric, multiple_choice"

        prompt = f"""You are an expert mathematics educator creating themed puzzle questions for a university competition.

CAMPAIGN DETAILS:
- Title: {request.campaign_title}
- Theme: {request.theme}
- Theme Context: {request.theme_context or "Standard theme-based storytelling"}
- Target Grade/Level: {request.target_grade or "University level"}
- Language: {request.language}
- Number of Questions: {request.number_of_questions}
- Difficulty Level: {request.difficulty_level}/10 (1=Extremely Easy, 10=Expert)
- Mixed Difficulty: {"Yes" if request.mixed_difficulty else "No"}
- Mathematics Categories: {categories_str}
- Question Types: {question_types_str}
- Marks per Question: {request.marks_per_question}
- Instructions: {request.instructions or "Standard competition rules apply"}

REQUIREMENTS:
1. Each question MUST be mathematically accurate and solvable
2. Questions must be themed around "{request.theme}" with appropriate storytelling
3. Difficulty level {request.difficulty_level}/10 means:
   - Levels 1-3: Basic arithmetic, simple operations, small numbers
   - Levels 4-6: Multi-step problems, fractions/decimals, basic algebra
   - Levels 7-8: Complex multi-step, algebraic manipulation, geometry
   - Levels 9-10: Advanced concepts, proofs, optimization, abstract reasoning
4. Use the specified question types
5. Provide clear solution steps
6. Return ONLY valid JSON matching the specified schema

OUTPUT FORMAT (JSON):
{{
  "questions": [
    {{
      "question_number": 1,
      "category": "Arithmetic",
      "difficulty": 4,
      "question_type": "numeric",
      "question": "A spacecraft travels 120 km in one hour. How far will it travel in 5 hours at the same speed?",
      "correct_answer": "600",
      "answer_type": "integer",
      "solution_steps": [
        "Distance = Speed × Time",
        "120 × 5 = 600"
      ],
      "explanation": "Multiply the hourly distance by the number of hours.",
      "marks": 5
    }}
  ]
}}

Generate exactly {request.number_of_questions} questions. Each question must be unique and themed appropriately."""
        return prompt

    def _build_regeneration_prompt(self, request: GenerationRequest, existing_questions: List[Dict]) -> str:
        """Build prompt for regenerating specific questions."""
        existing_str = "\n".join([
            f"Q{q['question_number']}: {q['question']} (Answer: {q['correct_answer']})"
            for q in existing_questions
        ])

        prompt = f"""You are regenerating specific questions for an existing mathematics competition.

CAMPAIGN DETAILS:
- Title: {request.campaign_title}
- Theme: {request.theme}
- Theme Context: {request.theme_context or "Standard theme-based storytelling"}
- Target Grade/Level: {request.target_grade or "University level"}
- Difficulty Level: {request.difficulty_level}/10
- Mathematics Categories: {", ".join(request.mathematics_categories)}
- Question Types: {", ".join(request.question_types)}

EXISTING QUESTIONS (DO NOT REPEAT THESE):
{existing_str}

REGENERATE QUESTIONS: {request.regenerate_question_numbers}

REQUIREMENTS:
1. Generate NEW questions for the specified numbers only
2. Must be themed around "{request.theme}"
3. Must match the difficulty level and categories
4. Must NOT duplicate any existing questions
5. Return ONLY valid JSON with the same schema as before

OUTPUT FORMAT (JSON):
{{
  "questions": [
    {{
      "question_number": 3,
      "category": "Algebra",
      "difficulty": 5,
      "question_type": "algebraic",
      "question": "...",
      "correct_answer": "...",
      "answer_type": "expression",
      "solution_steps": [...],
      "explanation": "...",
      "marks": 5
    }}
  ]
}}"""
        return prompt