"""
ThemeMath Backend - Database Models
"""
import enum
from datetime import datetime, timezone
from typing import Optional, List
from uuid import UUID, uuid4

from sqlalchemy import (
    String,
    Text,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Enum as SQLEnum,
    UniqueConstraint,
    Index,
    JSON,
    BigInteger,
    SmallInteger,
    CheckConstraint,
    Column,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, declared_attr
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User roles."""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class CampaignStatus(str, enum.Enum):
    """Campaign lifecycle status."""
    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    PUBLISHED = "published"
    CLOSED = "closed"
    ARCHIVED = "archived"


class QuestionType(str, enum.Enum):
    """Question types."""
    MULTIPLE_CHOICE = "multiple_choice"
    NUMERIC = "numeric"
    INTEGER = "integer"
    DECIMAL = "decimal"
    FRACTION = "fraction"
    ALGEBRAIC = "algebraic"
    SHORT_TEXT = "short_text"
    MULTI_STEP = "multi_step"

    # New Puzzle Types
    SUDOKU = "sudoku"
    KENKEN = "kenken"
    KAKURO = "kakuro"
    LOGIC_GRID = "logic_grid"
    NUMBER_MAZE = "number_maze"
    CROSSMATH = "crossmath"
    MATH_RIDDLE = "math_riddle"
    VISUAL_PUZZLE = "visual_puzzle"
    MINI_GAME = "mini_game"
    MAGIC_SQUARE = "magic_square"
    FUTOSHIKI = "futoshiki"
    HITORI = "hitori"
    NONOGRAM = "nonogram"
    SLITHERLINK = "slitherlink"


class AnswerType(str, enum.Enum):
    """Answer types for validation."""
    INTEGER = "integer"
    DECIMAL = "decimal"
    FRACTION = "fraction"
    EXPRESSION = "expression"
    TEXT = "text"
    CHOICE = "choice"


class QuestionStatus(str, enum.Enum):
    """Question approval status."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVIEW = "needs_review"


class PosterMode(str, enum.Enum):
    """Poster generation mode."""
    CHALLENGE = "challenge"
    FULL_PUZZLE_SHEET = "full_puzzle_sheet"


class PosterFormat(str, enum.Enum):
    """Poster export formats."""
    PDF = "pdf"
    PNG = "png"
    LATEX = "latex"
    SVG = "svg"


class PrintSize(str, enum.Enum):
    """Print paper sizes."""
    A4_PORTRAIT = "a4_portrait"
    A4_LANDSCAPE = "a4_landscape"
    A3_PORTRAIT = "a3_portrait"
    A3_LANDSCAPE = "a3_landscape"
    CUSTOM = "custom"


class PuzzleCategory(str, enum.Enum):
    """Puzzle category for grouping."""
    LOGIC = "logic"
    ARITHMETIC = "arithmetic"
    SPATIAL = "spatial"
    WORD = "word"
    VISUAL = "visual"
    INTERACTIVE = "interactive"


class PuzzleDifficulty(str, enum.Enum):
    """Puzzle-specific difficulty levels."""
    BEGINNER = "beginner"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"
    MASTER = "master"


class PuzzleGenerationSource(str, enum.Enum):
    """Source of puzzle generation."""
    AI_GENERATED = "ai_generated"
    TEMPLATE_BASED = "template_based"
    HYBRID = "hybrid"
    MANUAL = "manual"
    WEB_SOURCED = "web_sourced"


class SubmissionStatus(str, enum.Enum):
    """Submission status."""
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    EVALUATED = "evaluated"
    NEEDS_REVIEW = "needs_review"


class AIProvider(str, enum.Enum):
    """AI providers."""
    OPENROUTER = "openrouter"
    ANTHROPIC = "anthropic"


class AIRequestStatus(str, enum.Enum):
    """AI request status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    FALLBACK_USED = "fallback_used"


class AuditAction(str, enum.Enum):
    """Audit log actions."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    PUBLISH = "publish"
    APPROVE = "approve"
    REJECT = "reject"
    GENERATE = "generate"
    EXPORT = "export"
    SUBMIT = "submit"
    VERIFY = "verify"


# =============================================================================
# Core Models
# =============================================================================

class User(Base):
    """Administrator/Teacher users."""
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.TEACHER, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    campaigns: Mapped[List["Campaign"]] = relationship("Campaign", back_populates="creator", foreign_keys="Campaign.creator_id")
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="user")
    ai_requests: Mapped[List["AIRequest"]] = relationship("AIRequest", back_populates="user")


class Role(Base):
    """Role definitions for RBAC."""
    __tablename__ = "roles"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    permissions: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class UserRoleAssignment(Base):
    """User-role assignments."""
    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uq_user_role"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    assigned_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Campaign(Base):
    """Mathematics competition campaigns."""
    __tablename__ = "campaigns"
    __table_args__ = (
        Index("ix_campaigns_status_created", "status", "created_at"),
        Index("ix_campaigns_creator_status", "creator_id", "status"),
        CheckConstraint("number_of_questions > 0", name="ck_campaign_questions_positive"),
        CheckConstraint("difficulty_level BETWEEN 1 AND 10", name="ck_campaign_difficulty_range"),
        CheckConstraint("marks_per_question > 0", name="ck_campaign_marks_positive"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    theme: Mapped[str] = mapped_column(String(255), nullable=False)
    theme_context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mathematics_categories: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    target_grade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    number_of_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    mixed_difficulty: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    submission_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    marks_per_question: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Advanced settings
    min_marks: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_marks: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    question_types: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    negative_marking: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    calculator_allowed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hints_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    explanations_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    random_question_order: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    random_answer_order: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resubmission_allowed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    max_resubmissions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    status: Mapped[CampaignStatus] = mapped_column(SQLEnum(CampaignStatus), default=CampaignStatus.DRAFT, nullable=False, index=True)
    creator_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    creator: Mapped["User"] = relationship("User", back_populates="campaigns", foreign_keys=[creator_id])
    questions: Mapped[List["Question"]] = relationship("Question", back_populates="campaign", cascade="all, delete-orphan", order_by="Question.question_number")
    posters: Mapped[List["Poster"]] = relationship("Poster", back_populates="campaign", cascade="all, delete-orphan")
    qr_token: Mapped[Optional["QRToken"]] = relationship("QRToken", back_populates="campaign", uselist=False, cascade="all, delete-orphan")
    submissions: Mapped[List["Submission"]] = relationship("Submission", back_populates="campaign")
    ai_requests: Mapped[List["AIRequest"]] = relationship("AIRequest", back_populates="campaign")
    versions: Mapped[List["CampaignVersion"]] = relationship("CampaignVersion", back_populates="campaign", cascade="all, delete-orphan", order_by="CampaignVersion.version_number")
    student_sessions: Mapped[List["StudentSession"]] = relationship("StudentSession", back_populates="campaign")


class Theme(Base):
    """Theme configurations."""
    __tablename__ = "themes"
    __table_args__ = (
        UniqueConstraint("name", name="uq_theme_name"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    storyline: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    characters: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    visual_style: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    vocabulary: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    math_storytelling_hints: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    color_palette: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class Question(Base):
    """Generated and approved questions/puzzles."""
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("campaign_id", "question_number", name="uq_campaign_question_number"),
        Index("ix_questions_campaign_status", "campaign_id", "status"),
        Index("ix_questions_type_status", "question_type", "status"),
        CheckConstraint("difficulty BETWEEN 1 AND 10", name="ck_question_difficulty_range"),
        CheckConstraint("marks > 0", name="ck_question_marks_positive"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    question_type: Mapped[QuestionType] = mapped_column(SQLEnum(QuestionType), nullable=False, index=True)
    
    # Puzzle classification
    puzzle_category: Mapped[Optional[PuzzleCategory]] = mapped_column(SQLEnum(PuzzleCategory), nullable=True)
    puzzle_difficulty: Mapped[Optional[PuzzleDifficulty]] = mapped_column(SQLEnum(PuzzleDifficulty), nullable=True)
    generation_source: Mapped[PuzzleGenerationSource] = mapped_column(SQLEnum(PuzzleGenerationSource), default=PuzzleGenerationSource.AI_GENERATED, nullable=False)
    
    # Content
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # choices, variables, puzzle grid, clues, etc.
    correct_answer: Mapped[str] = mapped_column(Text, nullable=False)
    answer_type: Mapped[AnswerType] = mapped_column(SQLEnum(AnswerType), nullable=False)
    solution_steps: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    marks: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    
    # Puzzle-specific data
    puzzle_config_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("puzzle_configs.id"), nullable=True)
    puzzle_template_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("puzzle_templates.id"), nullable=True)
    puzzle_state: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # Current state for interactive puzzles
    puzzle_solution: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # Full solution data
    
    # Theme adaptation
    theme_adaptation: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # How theme was applied
    themed_elements: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Themed replacements
    
    # Validation & Generation
    status: Mapped[QuestionStatus] = mapped_column(SQLEnum(QuestionStatus), default=QuestionStatus.PENDING, nullable=False, index=True)
    validated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    validation_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    validation_details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Detailed validation results
    generated_by_provider: Mapped[AIProvider] = mapped_column(SQLEnum(AIProvider), nullable=True)
    generated_by_model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    generation_prompt_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    generation_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # AI generation details
    
    # Approval
    approved_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="questions")
    versions: Mapped[List["QuestionVersion"]] = relationship("QuestionVersion", back_populates="question", cascade="all, delete-orphan")
    submission_answers: Mapped[List["SubmissionAnswer"]] = relationship("SubmissionAnswer", back_populates="question")
    approved_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[approved_by])
    puzzle_config: Mapped[Optional["PuzzleConfig"]] = relationship("PuzzleConfig", foreign_keys=[puzzle_config_id])
    puzzle_template: Mapped[Optional["PuzzleTemplate"]] = relationship("PuzzleTemplate", foreign_keys=[puzzle_template_id])


class QuestionVersion(Base):
    """Question edit history."""
    __tablename__ = "question_versions"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    question_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    correct_answer: Mapped[str] = mapped_column(Text, nullable=False)
    answer_type: Mapped[AnswerType] = mapped_column(SQLEnum(AnswerType), nullable=False)
    solution_steps: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    marks: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    changed_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    change_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    question: Mapped["Question"] = relationship("Question", back_populates="versions")
    changed_by_user: Mapped["User"] = relationship("User")


class Poster(Base):
    """Generated posters."""
    __tablename__ = "posters"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    mode: Mapped[PosterMode] = mapped_column(SQLEnum(PosterMode), default=PosterMode.CHALLENGE, nullable=False)
    template_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("poster_templates.id"), nullable=True)
    color_palette: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    typography: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    background: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decorative_elements: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    illustration_style: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    question_arrangement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    qr_placement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    institutional_branding: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    footer_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    print_size: Mapped[PrintSize] = mapped_column(SQLEnum(PrintSize), default=PrintSize.A4_PORTRAIT, nullable=False)
    custom_width_mm: Mapped[Optional[float]] = mapped_column(nullable=True)
    custom_height_mm: Mapped[Optional[float]] = mapped_column(nullable=True)
    latex_source: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pdf_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    png_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    generated_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Web-sourced background image
    background_image_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("web_image_sources.id"), nullable=True)
    
    # QR Code placement customization
    qr_corner: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # "top-right", "top-left", "bottom-right", "bottom-left"
    qr_size_percent: Mapped[Optional[float]] = mapped_column(nullable=True)
    qr_margin_percent: Mapped[Optional[float]] = mapped_column(nullable=True)
    qr_design: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Custom QR styling
    
    # Puzzle-specific poster data
    puzzle_preview_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Puzzle preview for poster
    show_puzzle_preview: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Attribution for web-sourced content
    background_attribution: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="posters")
    template: Mapped[Optional["PosterTemplate"]] = relationship("PosterTemplate")
    generated_by_user: Mapped["User"] = relationship("User")
    background_image: Mapped[Optional["WebImageSource"]] = relationship("WebImageSource", foreign_keys=[background_image_id])


class PosterTemplate(Base):
    """Reusable poster templates."""
    __tablename__ = "poster_templates"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mode: Mapped[PosterMode] = mapped_column(SQLEnum(PosterMode), nullable=False)
    latex_template: Mapped[str] = mapped_column(Text, nullable=False)  # Jinja2 template
    default_color_palette: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    default_typography: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    placeholder_config: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class PuzzleConfig(Base):
    """Configuration for each puzzle type - defines grid sizes, rules, constraints."""
    __tablename__ = "puzzle_configs"
    __table_args__ = (
        UniqueConstraint("puzzle_type", "difficulty_level", name="uq_puzzle_config_type_diff"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    puzzle_type: Mapped[QuestionType] = mapped_column(SQLEnum(QuestionType), nullable=False, index=True)
    category: Mapped[PuzzleCategory] = mapped_column(SQLEnum(PuzzleCategory), nullable=False)
    difficulty_level: Mapped[PuzzleDifficulty] = mapped_column(SQLEnum(PuzzleDifficulty), nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Grid/Structure Configuration (JSON for flexibility)
    grid_config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # Example for Sudoku: {"grid_size": 9, "subgrid_size": 3, "min_givens": 17}
    # Example for KenKen: {"grid_size": 6, "cage_count_range": [8, 15]}
    # Example for Kakuro: {"grid_width": 9, "grid_height": 9, "sum_range": [3, 45]}

    # Generation Parameters
    generation_params: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # Example: {"algorithm": "backtracking", "symmetry": "rotational", "unique_solution": true}

    # Validation Rules
    validation_rules: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # Example: {"check_unique_solution": true, "verify_solvability": true}

    # UI Configuration for Frontend Player
    ui_config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # Example: {"cell_size": 40, "show_candidates": true, "allow_pencil_marks": true, "themeable": true}

    # Scoring
    base_score: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    time_bonus_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hint_penalty: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    mistake_penalty: Mapped[int] = mapped_column(Integer, default=5, nullable=False)

    # Web Sourcing (for picking from web)
    web_source_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # Example: {"search_terms": ["sudoku puzzle"], "allowed_domains": ["puzzle-site.com"], "min_quality_score": 0.8}

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class PuzzleTemplate(Base):
    """Pre-built puzzle templates with fixed structure - used for template-based generation."""
    __tablename__ = "puzzle_templates"
    __table_args__ = (
        UniqueConstraint("name", name="uq_puzzle_template_name"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    puzzle_type: Mapped[QuestionType] = mapped_column(SQLEnum(QuestionType), nullable=False, index=True)
    category: Mapped[PuzzleCategory] = mapped_column(SQLEnum(PuzzleCategory), nullable=False)
    difficulty_level: Mapped[PuzzleDifficulty] = mapped_column(SQLEnum(PuzzleDifficulty), nullable=False)

    # Template Data - the actual puzzle structure
    template_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # For Sudoku: {"grid": [[0,0,3,...], ...], "solution": [[5,3,4,...], ...], "difficulty": "medium"}
    # For Logic Grid: {"categories": [...], "clues": [...], "solution": {...}}

    # Theme adaptation
    theme_adaptations: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # How to adapt this template for different themes
    # Example: {"character_replacements": {"numbers": "themed_objects"}, "story_wrapper": "..."}

    # Visual assets
    background_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    icon_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    color_scheme: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Generation metadata
    source: Mapped[PuzzleGenerationSource] = mapped_column(SQLEnum(PuzzleGenerationSource), default=PuzzleGenerationSource.TEMPLATE_BASED, nullable=False)
    source_reference: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # URL, citation, etc.

    # Usage stats
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_solve_time_seconds: Mapped[Optional[float]] = mapped_column(nullable=True)
    avg_rating: Mapped[Optional[float]] = mapped_column(nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)


class WebImageSource(Base):
    """Cached web-sourced images for poster backgrounds and puzzle themes."""
    __tablename__ = "web_image_sources"
    __table_args__ = (
        UniqueConstraint("search_hash", name="uq_web_image_search"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    search_query: Mapped[str] = mapped_column(String(500), nullable=False)
    search_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)  # Hash of query+params
    theme: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    puzzle_type: Mapped[Optional[QuestionType]] = mapped_column(SQLEnum(QuestionType), nullable=True)

    # Image data
    image_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    local_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)  # Downloaded copy
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    format: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Attribution
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    author: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    attribution_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Quality/Usage
    quality_score: Mapped[float] = mapped_column(default=0.0, nullable=False)  # 0-1
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approved_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)  # Cache expiry


class QRToken(Base):
    """Public QR campaign tokens."""
    __tablename__ = "qr_tokens"
    __table_args__ = (
        UniqueConstraint("token", name="uq_qr_token"),
        Index("ix_qr_tokens_campaign_active", "campaign_id", "is_active"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    scan_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_scanned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # QR Code Customization
    qr_design: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Colors, logo, style
    qr_corner_placement: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # "top-right", "top-left", "bottom-right", "bottom-left"
    qr_size_percent: Mapped[Optional[float]] = mapped_column(nullable=True)  # Percentage of poster size
    qr_margin_percent: Mapped[Optional[float]] = mapped_column(nullable=True)  # Margin from edge

    # Web-sourced QR background
    qr_background_image_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("web_image_sources.id"), nullable=True)

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="qr_token")
    qr_background_image: Mapped[Optional["WebImageSource"]] = relationship("WebImageSource", foreign_keys=[qr_background_image_id])


class Student(Base):
    """Verified student identities."""
    __tablename__ = "students"
    __table_args__ = (
        UniqueConstraint("email", name="uq_student_email"),
        Index("ix_students_email_verified", "email", "is_verified"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    email_domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # For leaderboard privacy
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    email_verifications: Mapped[List["EmailVerification"]] = relationship("EmailVerification", back_populates="student", cascade="all, delete-orphan")
    submissions: Mapped[List["Submission"]] = relationship("Submission", back_populates="student")


class EmailVerification(Base):
    """OTP/email verification records."""
    __tablename__ = "email_verifications"
    __table_args__ = (
        Index("ix_email_verifications_student_campaign", "student_id", "campaign_id"),
        Index("ix_email_verifications_otp_hash_expires", "otp_hash", "expires_at"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    student_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    otp_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    student: Mapped["Student"] = relationship("Student", back_populates="email_verifications")
    campaign: Mapped[Optional["Campaign"]] = relationship("Campaign")


class Submission(Base):
    """Student campaign submissions."""
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("student_id", "campaign_id", "attempt_number", name="uq_submission_student_campaign_attempt"),
        Index("ix_submissions_campaign_status", "campaign_id", "status"),
        Index("ix_submissions_student_campaign", "student_id", "campaign_id"),
        Index("ix_submissions_submitted_at", "submitted_at"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[SubmissionStatus] = mapped_column(SQLEnum(SubmissionStatus), default=SubmissionStatus.IN_PROGRESS, nullable=False, index=True)
    answers: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # question_id -> answer
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    evaluated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    percentage: Mapped[Optional[float]] = mapped_column(nullable=True)
    evaluation_details: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    time_taken_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="submissions")
    student: Mapped["Student"] = relationship("Student", back_populates="submissions")
    answers_detail: Mapped[List["SubmissionAnswer"]] = relationship("SubmissionAnswer", back_populates="submission", cascade="all, delete-orphan")


class SubmissionAnswer(Base):
    """Individual answers in a submission."""
    __tablename__ = "submission_answers"
    __table_args__ = (
        UniqueConstraint("submission_id", "question_id", name="uq_submission_answer"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    submission_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    marks_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    evaluation_details: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    evaluated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    evaluated_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    submission: Mapped["Submission"] = relationship("Submission", back_populates="answers_detail")
    question: Mapped["Question"] = relationship("Question", back_populates="submission_answers")
    evaluated_by_user: Mapped[Optional["User"]] = relationship("User")


class AIRequest(Base):
    """AI provider request logging."""
    __tablename__ = "ai_requests"
    __table_args__ = (
        Index("ix_ai_requests_campaign_provider", "campaign_id", "provider"),
        Index("ix_ai_requests_status_created", "status", "created_at"),
        Index("ix_ai_requests_user_created", "user_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    campaign_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True)
    provider: Mapped[AIProvider] = mapped_column(SQLEnum(AIProvider), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    request_type: Mapped[str] = mapped_column(String(50), nullable=False)  # "generate_questions", "regenerate_question", etc.
    prompt_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completion_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_tokens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    estimated_cost: Mapped[Optional[float]] = mapped_column(nullable=True)
    status: Mapped[AIRequestStatus] = mapped_column(SQLEnum(AIRequestStatus), default=AIRequestStatus.PENDING, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fallback_provider: Mapped[Optional[AIProvider]] = mapped_column(SQLEnum(AIProvider), nullable=True)
    request_duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    response_data: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)  # Store structured response
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", back_populates="ai_requests")
    campaign: Mapped[Optional["Campaign"]] = relationship("Campaign", back_populates="ai_requests")


class AuditLog(Base):
    """Administrative activity audit logs."""
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_user_action", "user_id", "action"),
        Index("ix_audit_logs_resource", "resource_type", "resource_id"),
        Index("ix_audit_logs_created_at", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[AuditAction] = mapped_column(SQLEnum(AuditAction), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    old_values: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    new_values: Mapped[Optional[str]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", back_populates="audit_logs")


class CampaignVersion(Base):
    """Immutable snapshots of published campaigns for reproducibility."""
    __tablename__ = "campaign_versions"
    __table_args__ = (
        UniqueConstraint("campaign_id", "version_number", name="uq_campaign_version"),
        Index("ix_campaign_versions_campaign", "campaign_id"),
        Index("ix_campaign_versions_created", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)

    # Snapshot of campaign data at time of publishing
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    theme: Mapped[str] = mapped_column(String(255), nullable=False)
    theme_context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mathematics_categories: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    target_grade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    number_of_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    mixed_difficulty: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    submission_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    marks_per_question: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    min_marks: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_marks: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    question_types: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    negative_marking: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    calculator_allowed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hints_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    explanations_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    random_question_order: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    random_answer_order: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resubmission_allowed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    max_resubmissions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Snapshot of questions at publish time
    questions_snapshot: Mapped[List[dict]] = mapped_column(JSON, default=list, nullable=False)

    # Snapshot of poster configs
    posters_snapshot: Mapped[List[dict]] = mapped_column(JSON, default=list, nullable=False)

    # QR token at time of publishing
    qr_token_snapshot: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign", backref="versions")
    creator: Mapped["User"] = relationship("User")


class StudentSession(Base):
    """Student participation sessions with attempt tracking."""
    __tablename__ = "student_sessions"
    __table_args__ = (
        UniqueConstraint("campaign_id", "student_id", "attempt_number", name="uq_session_attempt"),
        Index("ix_student_sessions_campaign_student", "campaign_id", "student_id"),
        Index("ix_student_sessions_status", "status"),
        Index("ix_student_sessions_started", "started_at"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_version_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("campaign_versions.id", ondelete="SET NULL"), nullable=True)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)

    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)  # active, submitted, graded, abandoned
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    time_spent_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Answers in progress (for auto-save)
    current_answers: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    campaign: Mapped["Campaign"] = relationship("Campaign")
    student: Mapped["Student"] = relationship("Student")
    campaign_version: Mapped[Optional["CampaignVersion"]] = relationship("CampaignVersion")


class ManualGrade(Base):
    """Manual grading overrides by teachers."""
    __tablename__ = "manual_grades"
    __table_args__ = (
        UniqueConstraint("submission_id", "question_id", name="uq_manual_grade"),
        Index("ix_manual_grades_grader", "graded_by"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    submission_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    graded_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)

    original_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    adjusted_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    submission: Mapped["Submission"] = relationship("Submission")
    question: Mapped["Question"] = relationship("Question")
    grader: Mapped["User"] = relationship("User")


# ===== Add to Campaign model =====
# Add after the existing relationships in Campaign class:
#    versions: Mapped[List["CampaignVersion"]] = relationship("CampaignVersion", back_populates="campaign", cascade="all, delete-orphan", order_by="CampaignVersion.version_number")
#    student_sessions: Mapped[List["StudentSession"]] = relationship("StudentSession", back_populates="campaign")
    class SystemSetting(Base):
        """Non-secret system configurations."""
        __tablename__ = "system_settings"
    __table_args__ = (
        UniqueConstraint("key", name="uq_system_setting_key"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    key: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    value_type: Mapped[str] = mapped_column(String(20), default="string", nullable=False)  # string, int, float, bool, json
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    category: Mapped[str] = mapped_column(String(50), default="general", nullable=False)
    updated_by: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)