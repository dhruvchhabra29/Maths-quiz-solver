"""Security regression tests covering authentication, authorization, injection, SSRF, and config hardening."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_student_session_token,
    decrypt_secret,
    encrypt_secret,
    hash_otp,
    verify_otp,
)
from app.main import app
from app.models import CampaignStatus, UserRole
from app.services.latex_renderer import LaTeXRenderer
from app.services.math_validator import MathValidator
from app.services.poster_generator import PosterGenerator
from app.services.puzzle_generator import PuzzleGenerator
from app.services.qr_generator import QRCodeGenerator
from app.services.web_image_service import WebImageService


def _scalar_result(value):
    res = MagicMock()
    res.scalar_one_or_none.return_value = value
    res.scalar.return_value = value
    return res


def _scalars_result(items):
    res = MagicMock()
    scalars = MagicMock()
    scalars.all.return_value = items
    res.scalars.return_value = scalars
    return res


def test_settings_production_validation():
    base = {
        "SECRET_KEY": "a" * 40,
        "DATABASE_URL": "postgresql+asyncpg://u:p@localhost/db",
    }
    with pytest.raises(ValidationError):
        Settings(**base, ENVIRONMENT="production", DEBUG=True, SESSION_COOKIE_SECURE=True)

    with pytest.raises(ValidationError):
        Settings(**base, ENVIRONMENT="production", DEBUG=False, SESSION_COOKIE_SECURE=False)

    with pytest.raises(ValidationError):
        Settings(**base, CORS_ORIGINS="*", CORS_ALLOW_CREDENTIALS=True)

    valid = Settings(**base, ENVIRONMENT="production", DEBUG=False, SESSION_COOKIE_SECURE=True)
    assert valid.DEBUG is False


def test_otp_hmac_and_secret_encryption():
    otp = "482910"
    hashed = hash_otp(otp)
    assert hashed != otp
    assert len(hashed) == 64
    assert verify_otp(otp, hashed) is True
    assert verify_otp("000000", hashed) is False

    secret = "sk-or-v1-supersecretkey123456"
    enc = encrypt_secret(secret)
    assert enc.startswith("enc:")
    assert secret not in enc
    assert decrypt_secret(enc) == secret


def test_safe_eval_arithmetic_blocks_code_execution():
    assert PuzzleGenerator._safe_eval_arithmetic("120 / 3") == 40.0
    assert PuzzleGenerator._safe_eval_arithmetic("10 - 3") == 7
    with pytest.raises(ValueError):
        PuzzleGenerator._safe_eval_arithmetic("__import__('os').system('echo pwned')")
    with pytest.raises(ValueError):
        PuzzleGenerator._safe_eval_arithmetic("(lambda: 1)()")


def test_latex_escaping_single_pass_and_template_sandbox(tmp_path):
    pg = PosterGenerator()
    escaped = pg._escape_latex(r"A & B \ C % $ # _ { } ~ ^")
    assert r"\&" in escaped
    assert r"\textbackslash{}" in escaped
    # Ensure '&' replacement wasn't corrupted by backslash replacement
    assert r"\textbackslash{}&" not in escaped

    lr = LaTeXRenderer()
    assert lr.escape_latex(r"100% & \test") == r"100\% \& \textbackslash{}test"

    with pytest.raises(ValueError):
        PosterGenerator.validate_template_source(r"\immediate\write18{id}")
    with pytest.raises(ValueError):
        PosterGenerator.validate_template_source(r"\input{/etc/passwd}")

    # SSTI attempt inside SandboxedEnvironment must fail
    from jinja2.exceptions import SecurityError

    tmpl = pg.jinja_env.from_string("{{ cycler.__init__.__globals__ }}")
    with pytest.raises(SecurityError):
        tmpl.render()


def test_qr_and_latex_path_traversal_blocked(tmp_path):
    qr = QRCodeGenerator()
    qr.output_dir = tmp_path
    # Path.name strips directory traversal; verify resolved path stays inside output_dir
    out = qr._safe_output_path("../../evil.png")
    assert out.parent == tmp_path.resolve()
    assert out.name == "evil.png"
    with pytest.raises(ValueError):
        qr._safe_output_path("")


def test_math_validator_blocks_unsafe_expressions():
    mv = MathValidator()
    with pytest.raises(ValueError):
        mv._safe_parse_expr("9**9**9**9")
    with pytest.raises(ValueError):
        mv._safe_parse_expr("__import__('os').system('id')")
    with pytest.raises(ValueError):
        mv._safe_parse_expr("x" * 600)
    assert mv.evaluate_expression("2 + 3 * 4") == 14.0


def test_web_image_ssrf_validation():
    svc = WebImageService(MagicMock())
    assert svc._validate_image_url("http://images.unsplash.com/a.jpg") is False
    assert svc._validate_image_url("file:///etc/passwd") is False
    assert svc._validate_image_url("https://169.254.169.254/latest/meta-data/") is False
    assert svc._validate_image_url("https://127.0.0.1/secret") is False
    assert svc._validate_image_url("https://evil.example.com/a.jpg") is False


def test_auth_rejects_query_token_and_deactivated_user():
    user_id = uuid4()
    token = create_access_token({"sub": str(user_id), "email": "t@u.edu", "role": "teacher"})
    inactive_user = SimpleNamespace(
        id=user_id,
        email="t@u.edu",
        full_name="Teacher",
        role=UserRole.TEACHER,
        is_active=False,
        is_verified=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        last_login_at=None,
    )

    mock_db = AsyncMock()
    mock_db.execute.return_value = _scalar_result(inactive_user)
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        # Query-string token must not authenticate
        resp_q = client.get(f"/api/v1/auth/me?token={token}")
        assert resp_q.status_code == 401

        # Deactivated user with Bearer token must be rejected (403)
        resp_b = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp_b.status_code == 403
        assert resp_b.headers["X-Content-Type-Options"] == "nosniff"
        assert resp_b.headers["X-Frame-Options"] == "DENY"
    finally:
        app.dependency_overrides.clear()


def test_student_endpoints_require_session_and_omit_answers():
    client = TestClient(app)
    # Unauthenticated student question & submission reads must fail with 401
    assert client.get("/api/v1/student/campaign/sometoken/questions").status_code == 401
    assert client.get("/api/v1/submissions/student/me").status_code == 401
    assert (
        client.post(
            "/api/v1/submissions",
            json={
                "campaign_token": "sometoken",
                "email": "student@university.edu.in",
                "answers": [{"question_id": str(uuid4()), "answer": "4"}],
            },
        ).status_code
        == 401
    )


def test_student_questions_do_not_leak_answers():
    student_id = uuid4()
    campaign_id = uuid4()
    token = create_student_session_token(str(student_id), "s@university.edu.in", str(campaign_id))

    qr_obj = SimpleNamespace(is_active=True, expires_at=None)
    campaign_obj = SimpleNamespace(id=campaign_id, status=CampaignStatus.PUBLISHED)
    student_obj = SimpleNamespace(id=student_id, email="s@university.edu.in", is_verified=True)
    ver_obj = SimpleNamespace(id=uuid4(), verified_at=datetime.now(timezone.utc))
    q_obj = SimpleNamespace(
        id=uuid4(),
        campaign_id=campaign_id,
        question_number=1,
        category="Algebra",
        difficulty=3,
        question_type="numeric",
        question_text="What is 2 + 2?",
        question_data={"choices": []},
        correct_answer="4",
        answer_type="integer",
        solution_steps=["2 + 2 = 4"],
        explanation="Simple sum",
        marks=5,
        puzzle_category=None,
        puzzle_difficulty=None,
        puzzle_state={},
        theme_adaptation=None,
        themed_elements=None,
    )

    mock_db = AsyncMock()
    qr_result = MagicMock()
    qr_result.first.return_value = (qr_obj, campaign_obj)
    mock_db.execute.side_effect = [
        qr_result,
        _scalar_result(student_obj),
        _scalar_result(ver_obj),
        _scalars_result([q_obj]),
    ]
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        resp = client.get(
            "/api/v1/student/campaign/valid-qr/questions",
            headers={"X-Student-Token": token},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body) == 1
        assert body[0]["question_text"] == "What is 2 + 2?"
        assert "correct_answer" not in body[0]
        assert "solution_steps" not in body[0]
        assert "explanation" not in body[0]
    finally:
        app.dependency_overrides.clear()


def test_settings_blocks_sensitive_keys_and_route_shadowing():
    admin_id = uuid4()
    token = create_access_token({"sub": str(admin_id), "email": "sa@u.edu", "role": "super_admin"})
    sa_user = SimpleNamespace(
        id=admin_id,
        email="sa@u.edu",
        full_name="Super Admin",
        role=UserRole.SUPER_ADMIN,
        is_active=True,
        is_verified=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        last_login_at=None,
    )

    mock_db = AsyncMock()
    mock_db.execute.side_effect = [
        _scalar_result(sa_user),  # get_current_user
        _scalars_result(
            [
                SimpleNamespace(
                    key="openrouter_api_key",
                    value="secret-leak",
                    value_type="string",
                    is_public=True,
                ),
                SimpleNamespace(
                    key="site_banner",
                    value="Welcome",
                    value_type="string",
                    is_public=True,
                ),
            ]
        ),
    ]
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        # Sensitive key cannot be read via /settings/{key}
        resp_key = client.get(
            "/api/v1/settings/openrouter_api_key",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp_key.status_code == 403

        # /settings/public/config is not shadowed by /{key} and excludes sensitive keys
        resp_pub = client.get("/api/v1/settings/public/config")
        assert resp_pub.status_code == 200
        assert resp_pub.json() == {"site_banner": "Welcome"}
    finally:
        app.dependency_overrides.clear()


def test_campaign_ownership_enforced_for_publish():
    teacher_id = uuid4()
    other_teacher_id = uuid4()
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
    other_campaign = SimpleNamespace(
        id=campaign_id,
        creator_id=other_teacher_id,
        status=CampaignStatus.DRAFT,
    )

    mock_db = AsyncMock()
    mock_db.execute.side_effect = [
        _scalar_result(teacher_user),
        _scalar_result(other_campaign),
    ]
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        resp = client.post(
            f"/api/v1/campaigns/{campaign_id}/publish",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 403
    finally:
        app.dependency_overrides.clear()
