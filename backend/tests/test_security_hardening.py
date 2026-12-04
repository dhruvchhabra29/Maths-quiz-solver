"""Regression tests for the second security-hardening pass."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.v1.students import _resolve_campaign_id
from app.core.database import get_db
from app.core.permissions import CurrentUser, Role, get_current_user
from app.core.sanitizers import sanitize_student_payload
from app.core.security import create_access_token
from app.main import app
from app.models import AnswerType, CampaignStatus, UserRole
from app.schemas import StudentQuestionResponse, SubmissionAnswerRequest
from app.services.answer_evaluator import AnswerEvaluator
from app.services.latex_renderer import _safe_subprocess_env
from app.services.math_validator import MathValidator
from app.services.poster_generator import PosterGenerator


def _scalar_result(value):
    res = MagicMock()
    res.scalar_one_or_none.return_value = value
    res.scalar.return_value = value
    return res


# ---------------------------------------------------------------------------
# Student payload sanitization
# ---------------------------------------------------------------------------

def test_sanitizer_strips_answers_recursively_without_mutating_input():
    payload = {
        "choices": [
            {"label": "A", "text": "1", "is_correct": True, "correct_answer": "1"},
            {"label": "B", "text": "2", "is_correct": False},
        ],
        "variables": {"a": 1},
        "puzzle_solution": {"grid": [[1]]},
        "nested": [{"Solution": "x", "keep": 1}],
    }

    clean = sanitize_student_payload(payload)

    assert clean["choices"][0] == {"label": "A", "text": "1"}
    assert clean["choices"][1] == {"label": "B", "text": "2"}
    assert "puzzle_solution" not in clean
    assert clean["nested"] == [{"keep": 1}]
    # The original payload must not be mutated.
    assert payload["choices"][0]["is_correct"] is True


def test_student_question_response_never_contains_answer_fields():
    response = StudentQuestionResponse(
        id=uuid4(),
        campaign_id=uuid4(),
        question_number=1,
        category="Logic",
        difficulty=3,
        question_type="multiple_choice",
        question_text="Pick one",
        question_data={
            "choices": [
                {"label": "A", "text": "1", "is_correct": True},
                {"label": "B", "text": "2", "is_correct": False},
            ],
            "answer": "A",
        },
        answer_type="choice",
        marks=5,
        puzzle_state={"solution": [1, 2], "grid": [0, 0]},
    )

    assert "answer" not in response.question_data
    assert "is_correct" not in response.question_data["choices"][0]
    assert "solution" not in response.puzzle_state
    assert response.puzzle_state["grid"] == [0, 0]


# ---------------------------------------------------------------------------
# Validation errors must not reflect submitted secrets
# ---------------------------------------------------------------------------

def test_validation_error_does_not_echo_password():
    async def _db_override():
        yield AsyncMock()

    app.dependency_overrides[get_db] = _db_override
    try:
        client = TestClient(app)
        secret = "S3cr3t!"  # deliberately too short, and distinctive
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "not-an-email", "password": secret},
        )
        assert resp.status_code == 422
        assert secret not in resp.text
        assert "not-an-email" not in resp.text
        assert "input" not in resp.text
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# OTP campaign resolution / QR lifecycle
# ---------------------------------------------------------------------------

def test_resolve_campaign_rejects_inactive_or_unpublished_qr():
    db = AsyncMock()
    campaign_id = uuid4()

    for qr, campaign, expected in [
        (
            SimpleNamespace(is_active=False, expires_at=None, campaign_id=campaign_id),
            SimpleNamespace(id=campaign_id, status=CampaignStatus.PUBLISHED),
            403,
        ),
        (
            SimpleNamespace(
                is_active=True,
                expires_at=datetime.now(timezone.utc).replace(year=2000),
                campaign_id=campaign_id,
            ),
            SimpleNamespace(id=campaign_id, status=CampaignStatus.PUBLISHED),
            403,
        ),
        (
            SimpleNamespace(is_active=True, expires_at=None, campaign_id=campaign_id),
            SimpleNamespace(id=campaign_id, status=CampaignStatus.DRAFT),
            403,
        ),
    ]:
        result = MagicMock()
        result.first.return_value = (qr, campaign)
        db.execute.return_value = result
        with pytest.raises(HTTPException) as exc:
            asyncio.run(_resolve_campaign_id(db, "token"))
        assert exc.value.status_code == expected


def test_resolve_campaign_rejects_draft_uuid_fallback():
    db = AsyncMock()
    result = MagicMock()
    result.first.return_value = None
    db.execute.return_value = result
    db.scalar.return_value = SimpleNamespace(id=uuid4(), status=CampaignStatus.DRAFT)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(_resolve_campaign_id(db, str(uuid4())))
    assert exc.value.status_code == 404


def test_get_theme_rejects_foreign_custom_theme():
    theme = SimpleNamespace(
        id=uuid4(),
        is_custom=True,
        created_by=uuid4(),
    )
    mock_db = AsyncMock()
    mock_db.execute.return_value = _scalar_result(theme)

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(
        id=str(uuid4()),
        email="teacher@university.edu.in",
        full_name="Teacher",
        role=Role.TEACHER,
    )
    try:
        client = TestClient(app)
        resp = client.get(f"/api/v1/themes/{theme.id}")
        assert resp.status_code == 403
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Campaign lifecycle cannot be changed through generic PATCH
# ---------------------------------------------------------------------------

def test_campaign_patch_cannot_set_status():
    teacher_id = uuid4()
    campaign_id = uuid4()
    token = create_access_token({"sub": str(teacher_id), "email": "t@u.edu", "role": "teacher"})
    teacher_user = SimpleNamespace(
        id=teacher_id,
        email="t@u.edu",
        full_name="Teacher",
        role=UserRole.TEACHER,
        is_active=True,
        is_verified=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        last_login_at=None,
    )
    campaign = SimpleNamespace(
        id=campaign_id,
        creator_id=teacher_id,
        status=CampaignStatus.DRAFT,
    )

    mock_db = AsyncMock()
    mock_db.execute.side_effect = [
        _scalar_result(teacher_user),
        _scalar_result(campaign),
    ]
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        resp = client.patch(
            f"/api/v1/campaigns/{campaign_id}",
            headers={"Authorization": f"Bearer {token}"},
            json={"status": "published"},
        )
        assert resp.status_code == 400
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Math expression complexity bounds
# ---------------------------------------------------------------------------

def test_math_validator_rejects_power_and_function_dos():
    validator = MathValidator()
    for expression in ["9**9**9", "9**9**9**9", "factorial(1000000)", "2**(9**9)"]:
        with pytest.raises(ValueError):
            validator._safe_parse_expr(expression)

    # Ordinary algebra must still work.
    assert validator._safe_parse_expr("x**2 + y**2") is not None
    assert validator.evaluate_expression("2 + 3 * 4") == 14.0


# ---------------------------------------------------------------------------
# LaTeX primitives
# ---------------------------------------------------------------------------

def test_latex_rejects_additional_dangerous_primitives():
    for payload in [
        r"\special{ps: malicious}",
        r"\pdfobj 1 0 obj",
        r"\pdfstartlink",
        r"\write18{id}",
        r"\directlua{os.execute('id')}",
    ]:
        with pytest.raises(ValueError):
            PosterGenerator.validate_template_source(payload)


def test_latex_subprocess_env_does_not_inherit_secrets(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "super-secret")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-secret")
    monkeypatch.setenv("PATH", "/usr/bin:/bin")

    env = _safe_subprocess_env()

    assert "SECRET_KEY" not in env
    assert "OPENROUTER_API_KEY" not in env
    assert env["PATH"] == "/usr/bin:/bin"
    assert env["openin_any"] == "p"
    assert env["openout_any"] == "p"


# ---------------------------------------------------------------------------
# Submission input bounds and scoring denominator
# ---------------------------------------------------------------------------

def test_submission_answer_length_is_capped():
    with pytest.raises(ValidationError):
        SubmissionAnswerRequest(question_id=uuid4(), answer="x" * 10_001)
    assert SubmissionAnswerRequest(question_id=uuid4(), answer="x" * 10_000)


def test_evaluator_counts_unanswered_questions_in_denominator():
    q1 = SimpleNamespace(
        id=uuid4(), marks=5, correct_answer="1", answer_type=AnswerType.INTEGER
    )
    q2 = SimpleNamespace(
        id=uuid4(), marks=5, correct_answer="2", answer_type=AnswerType.INTEGER
    )
    answer = SimpleNamespace(question_id=q1.id, answer="1")
    submission = SimpleNamespace(id=uuid4(), answers_detail=[answer])

    result = AnswerEvaluator().evaluate_submission(submission, [q1, q2])

    assert result.total_score == 5
    assert result.max_score == 10
    assert result.percentage == 50.0
