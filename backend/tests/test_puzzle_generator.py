"""Unit tests for the new question-generation service (puzzle_generator.py).

Run with:  cd backend && .venv/bin/python -m pytest tests/test_puzzle_generator.py -q
"""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models import AnswerType, Question, QuestionType
from app.services.puzzle_generator import _normalize_question, _to_answer_type, _to_question_type

TEST_ID = uuid4()


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("multiple_choice", QuestionType.MULTIPLE_CHOICE),
        ("numeric", QuestionType.NUMERIC),
        ("integer", QuestionType.INTEGER),
        ("decimal", QuestionType.DECIMAL),
        ("fraction", QuestionType.FRACTION),
        ("algebraic", QuestionType.ALGEBRAIC),
        ("short_text", QuestionType.SHORT_TEXT),
        ("multi_step", QuestionType.MULTI_STEP),
        ("unknown_type", QuestionType.NUMERIC),
    ],
)
def test_to_question_type(raw, expected):
    assert _to_question_type(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("integer", AnswerType.INTEGER),
        ("decimal", AnswerType.DECIMAL),
        ("fraction", AnswerType.FRACTION),
        ("expression", AnswerType.EXPRESSION),
        ("text", AnswerType.TEXT),
        ("choice", AnswerType.CHOICE),
        ("unknown", AnswerType.INTEGER),
    ],
)
def test_to_answer_type(raw, expected):
    assert _to_answer_type(raw) == expected


def _make_campaign():
    return SimpleNamespace(id=TEST_ID, questions=[])


def _question_kwargs(**overrides):
    base = {
        "question_number": 1,
        "category": "Algebra",
        "difficulty": 4,
        "question_type": "algebraic",
        "question": "Solve x + 3 = 7",
        "correct_answer": "4",
        "answer_type": "integer",
        "solution_steps": ["Subtract 3"],
        "explanation": "x = 7 - 3",
        "marks": 5,
    }
    base.update(overrides)
    return base


@pytest.mark.parametrize(
    "raw,expected",
    [
        (
            _question_kwargs(),
            {
                "campaign_id": TEST_ID,
                "question_number": 1,
                "category": "Algebra",
                "difficulty": 4,
                "question_type": QuestionType.ALGEBRAIC,
                "question_text": "Solve x + 3 = 7",
                "correct_answer": "4",
                "answer_type": AnswerType.INTEGER,
                "solution_steps": ["Subtract 3"],
                "explanation": "x = 7 - 3",
                "marks": 5,
            },
        ),
        (
            _question_kwargs(question_number=5, question_type="numeric", answer_type="decimal", category="Number", difficulty=1, question="What is 2 + 2?", explanation=None),
            {
                "campaign_id": TEST_ID,
                "question_number": 5,
                "category": "Number",
                "difficulty": 1,
                "question_type": QuestionType.NUMERIC,
                "question_text": "What is 2 + 2?",
                "correct_answer": "4",
                "answer_type": AnswerType.DECIMAL,
                "solution_steps": ["Subtract 3"],
                "explanation": None,
                "marks": 5,
            },
        ),
    ],
)
def test_normalize_question(raw, expected):
    from app.services.puzzle_generator import _normalize_question

    campaign = _make_campaign()
    q = _normalize_question(raw, campaign)
    for key, value in expected.items():
        assert getattr(q, key) == value
