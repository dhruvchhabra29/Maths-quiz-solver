"""
ThemeMath Backend - Question Generation Service

Completes the /api/v1/questions/generate and /questions/validate endpoints
that were previously returning HTTP 501. Orchestrates the AI providers
(OpenRouter primary, Anthropic fallback) via AIOrchestrator, validates
the generated questions deterministically via MathValidator, and persists
the approved-ready questions to the database.

See: services/ai/orchestrator.py (AI orchestration with fallback)
     services/math_validator.py (deterministic math validation)
"""

import hashlib
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import Question, QuestionStatus, QuestionType, AnswerType, Campaign
from app.services.ai.base import GenerationRequest
from app.services.ai.orchestrator import AIOrchestrator
from app.services.math_validator import MathValidator

logger = logging.getLogger(__name__)
settings = get_settings()


# ---------------------------------------------------------------------------
# AI -> DB type mapping
# ---------------------------------------------------------------------------

QUESTION_TYPE_MAP = {
    "multiple_choice": QuestionType.MULTIPLE_CHOICE,
    "numeric": QuestionType.NUMERIC,
    "integer": QuestionType.INTEGER,
    "decimal": QuestionType.DECIMAL,
    "fraction": QuestionType.FRACTION,
    "algebraic": QuestionType.ALGEBRAIC,
    "short_text": QuestionType.SHORT_TEXT,
    "multi_step": QuestionType.MULTI_STEP,
}

ANSWER_TYPE_MAP = {
    "integer": AnswerType.INTEGER,
    "decimal": AnswerType.DECIMAL,
    "fraction": AnswerType.FRACTION,
    "expression": AnswerType.EXPRESSION,
    "text": AnswerType.TEXT,
    "choice": AnswerType.CHOICE,
}


def _to_question_type(value: Any) -> QuestionType:
    """Map an AI-supplied question type string to the DB enum."""
    if isinstance(value, QuestionType):
        return value
    if isinstance(value, str):
        mapped = QUESTION_TYPE_MAP.get(value.strip().lower())
        if mapped is not None:
            return mapped
    logger.warning("Unknown question_type %r, defaulting to NUMERIC", value)
    return QuestionType.NUMERIC


def _to_answer_type(value: Any) -> AnswerType:
    """Map an AI-supplied answer type string to the DB enum."""
    if isinstance(value, AnswerType):
        return value
    if isinstance(value, str):
        mapped = ANSWER_TYPE_MAP.get(value.strip().lower())
        if mapped is not None:
            return mapped
    logger.warning("Unknown answer_type %r, defaulting to INTEGER", value)
    return AnswerType.INTEGER


def _normalize_question(raw: Dict[str, Any], campaign: Campaign) -> Question:
    """Convert a parsed AI question dict into a persistent Question model."""
    # Determine question number: prefer the AI's value, else assign sequentially.
    question_number = raw.get("question_number")
    if not isinstance(question_number, int) or question_number < 1:
        question_number = len(
            [q for q in campaign.questions if q.status == QuestionStatus.APPROVED]
            + [q for q in campaign.questions if q.status != QuestionStatus.APPROVED]
        ) + 1

    # Resolve question_data with defaults expected by the schema.
    question_data = raw.get("question_data")
    if not isinstance(question_data, dict):
        question_data = {}
    if "choices" not in question_data:
        question_data["choices"] = []
    if "variables" not in question_data:
        question_data["variables"] = {}
    if "metadata" not in question_data:
        question_data["metadata"] = {}

    return Question(
        campaign_id=campaign.id,
        question_number=question_number,
        category=raw.get("category", "General"),
        difficulty=int(raw.get("difficulty", 5)),
        question_type=_to_question_type(raw.get("question_type")),
        question_text=raw.get("question", ""),
        question_data=question_data,
        correct_answer=str(raw.get("correct_answer", "")),
        answer_type=_to_answer_type(raw.get("answer_type")),
        solution_steps=list(raw.get("solution_steps", []) or []),
        explanation=raw.get("explanation"),
        marks=int(raw.get("marks", 5)),
        status=QuestionStatus.PENDING,
        validated=False,
        validation_notes=None,
        generated_by_provider=None,
        generated_by_model=str(raw.get("model", "") or settings.OPENROUTER_MODEL),
        generation_prompt_hash=None,
        approved_by=None,
        approved_at=None,
    )


# ---------------------------------------------------------------------------
# Public service
# ---------------------------------------------------------------------------

class PuzzleGeneratorService:
    """Generate and persist themed questions for a campaign."""

    def __init__(self, db_session: AsyncSession, orchestrator: Optional[AIOrchestrator] = None):
        self.db = db_session
        self.orchestrator = orchestrator or AIOrchestrator(db_session)

    async def generate_for_campaign(self, campaign: Campaign, user_id: UUID) -> Dict[str, Any]:
        """Generate questions for a campaign and persist them.

        Returns a summary dict with counts and the AI request id.
        """
        if campaign.number_of_questions < 1:
            raise ValueError("Campaign must have at least 1 question")

        request = self._build_generation_request(campaign)
        result = await self.orchestrator.generate_questions(request, user_id, campaign.id)

        # Persist generated questions
        saved = []
        for q in result.questions:
            question = _normalize_question(q, campaign)
            question.generated_by_provider = result.provider_used
            question.generated_by_model = result.model_used
            # Stable prompt hash so regeneration can be deduplicated
            prompt_hash = self._hash_prompt(request)
            question.generation_prompt_hash = prompt_hash[:64]
            self.db.add(question)
            saved.append(question)

        await self.db.commit()
        await self.db.refresh(saved[-1] if saved else campaign)

        # Re-validate the persisted set
        validator = MathValidator()
        validation_results = [validator.validate_question(q) for q in saved]

        return {
            "ai_request_id": str(result.ai_request_id),
            "provider_used": result.provider_used.value,
            "model_used": result.model_used,
            "questions_generated": len(saved),
            "questions": [q for q in saved],
            "validation_results": [v.model_dump() for v in validation_results],
        }

    def _build_generation_request(self, campaign: Campaign) -> GenerationRequest:
        """Build the AI generation request from the campaign model."""
        return GenerationRequest(
            campaign_title=campaign.title,
            theme=campaign.theme,
            theme_context=campaign.theme_context,
            mathematics_categories=list(campaign.mathematics_categories),
            target_grade=campaign.target_grade,
            language=campaign.language,
            number_of_questions=campaign.number_of_questions,
            difficulty_level=campaign.difficulty_level,
            mixed_difficulty=campaign.mixed_difficulty,
            marks_per_question=campaign.marks_per_question,
            instructions=campaign.instructions,
            question_types=list(campaign.question_types),
        )

    @staticmethod
    def _hash_prompt(request: GenerationRequest) -> str:
        """Create a stable hash of the generation prompt for dedup logging."""
        prompt_str = (
            f"{request.campaign_title}{request.theme}{request.number_of_questions}"
            f"{request.difficulty_level}{request.mathematics_categories}"
            f"{request.question_types}"
        )
        return hashlib.sha256(prompt_str.encode()).hexdigest()[:64]


# ---------------------------------------------------------------------------
# Seeding default system data (themes + poster templates)
# ---------------------------------------------------------------------------

async def seed_default_data(db: AsyncSession) -> Dict[str, int]:
    """Insert the default system themes and poster templates if absent.

    Safe to call on every startup; idempotent via name/unique checks.
    """
    from app.models import Theme, PosterTemplate

    seeded = {"themes": 0, "templates": 0}

    themes = [
        {
            "name": "classic",
            "display_name": "Classic",
            "description": "Timeless, clean mathematics problems.",
            "context": "Standard themed storytelling for core competitions.",
            "storyline": None,
            "characters": [],
            "visual_style": None,
            "vocabulary": ["problem", "solution", "proof", "theorem"],
            "math_storytelling_hints": ["Clear phrasing", "Step-by-step reasoning"],
            "color_palette": {"primary": "#1e3a8a", "secondary": "#3b82f6", "accent": "#f59e0b", "background": "#ffffff", "text": "#1f2937"},
            "is_custom": False,
            "is_active": True,
            "created_by": None,
        },
        {
            "name": "space",
            "display_name": "Space",
            "description": "Explore mathematics among stars and galaxies.",
            "context": "Space-themed puzzles for young astronomers.",
            "storyline": "Traversing the solar system, calculating trajectories and orbits.",
            "characters": ["Apollo", "Luna", "Starfinder"],
            "visual_style": "Nebula gradients, rocket ships",
            "vocabulary": ["trajectory", "orbit", "gravity", "launch", "celestial"],
            "math_storytelling_hints": ["Use real distances and speeds", "Scale matters"],
            "color_palette": {"primary": "#0f1f6e", "secondary": "#2a6ef5", "accent": "#fbbf24", "background": "#0b0f2a", "text": "#e2e8f0"},
            "is_custom": False,
            "is_active": True,
            "created_by": None,
        },
        {
            "name": "sports",
            "display_name": "Sports",
            "description": "Mathematics of games, scores and statistics.",
            "context": "Sports-themed competition problems.",
            "storyline": "The championship math of the season.",
            "characters": ["Captain", "Scorekeeper", "Coach"],
            "visual_style": "Team colours, scoreboards",
            "vocabulary": ["score", "average", "probability", "statistics", "match"],
            "math_storytelling_hints": ["Real match scenarios", "Stats and averages"],
            "color_palette": {"primary": "#111827", "secondary": "#f97316", "accent": "#ef4444", "background": "#ffffff", "text": "#1f2937"},
            "is_custom": False,
            "is_active": True,
            "created_by": None,
        },
    ]

    for t in themes:
        existing = await db.execute(select(Theme).where(Theme.name == t["name"]))
        if existing.scalar_one_or_none():
            continue
        theme = Theme(**t, created_by=None if t["created_by"] is None else UUID(t["created_by"]))
        db.add(theme)
        seeded["themes"] += 1

    templates = [
        {
            "name": "Challenge Poster",
            "description": "Focused challenge set for a quick, high-impact poster.",
            "mode": "challenge",
            "latex_template": "",
            "default_color_palette": {"primary": "#1e3a8a", "secondary": "#3b82f6", "accent": "#f59e0b", "background": "#ffffff", "text": "#1f2937"},
            "default_typography": None,
            "placeholder_config": None,
            "is_system": True,
            "is_active": True,
            "created_by": None,
        },
        {
            "name": "Full Puzzle Sheet",
            "description": "A complete worksheet with every question on one page.",
            "mode": "full_puzzle_sheet",
            "latex_template": "",
            "default_color_palette": {"primary": "#111827", "secondary": "#3b82f6", "accent": "#8b5cf6", "background": "#ffffff", "text": "#1f2937"},
            "default_typography": None,
            "placeholder_config": None,
            "is_system": True,
            "is_active": True,
            "created_by": None,
        },
    ]

    for t in templates:
        existing = await db.execute(select(PosterTemplate).where(PosterTemplate.name == t["name"]))
        if existing.scalar_one_or_none():
            continue
        template = PosterTemplate(**t, created_by=None if t["created_by"] is None else UUID(t["created_by"]))
        db.add(template)
        seeded["templates"] += 1

    if seeded["themes"] or seeded["templates"]:
        await db.commit()

    return seeded
