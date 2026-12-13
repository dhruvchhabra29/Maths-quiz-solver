"""
ThemeMath Backend - Pydantic Schemas
API request/response validation models.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any, Literal
from uuid import UUID
from enum import Enum
from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict


# =============================================================================
# Enums (matching database)
# =============================================================================

class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"


class CampaignStatus(str, Enum):
    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    PUBLISHED = "published"
    CLOSED = "closed"
    ARCHIVED = "archived"


class QuestionType(str, Enum):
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


class AnswerType(str, Enum):
    INTEGER = "integer"
    DECIMAL = "decimal"
    FRACTION = "fraction"
    EXPRESSION = "expression"
    TEXT = "text"
    CHOICE = "choice"
    JSON = "json"


class QuestionStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVIEW = "needs_review"


class PosterMode(str, Enum):
    CHALLENGE = "challenge"
    FULL_PUZZLE_SHEET = "full_puzzle_sheet"


class PosterFormat(str, Enum):
    PDF = "pdf"
    PNG = "png"
    LATEX = "latex"
    SVG = "svg"


class PrintSize(str, Enum):
    A4_PORTRAIT = "a4_portrait"
    A4_LANDSCAPE = "a4_landscape"
    A3_PORTRAIT = "a3_portrait"
    A3_LANDSCAPE = "a3_landscape"
    CUSTOM = "custom"


class SubmissionStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    EVALUATED = "evaluated"
    NEEDS_REVIEW = "needs_review"


class AIProvider(str, Enum):
    OPENROUTER = "openrouter"
    ANTHROPIC = "anthropic"


class AIRequestStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    FALLBACK_USED = "fallback_used"


class AuditAction(str, Enum):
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
# Puzzle Enums
# =============================================================================

class PuzzleCategory(str, Enum):
    LOGIC = "logic"
    ARITHMETIC = "arithmetic"
    SPATIAL = "spatial"
    WORD = "word"
    VISUAL = "visual"
    INTERACTIVE = "interactive"


class PuzzleDifficulty(str, Enum):
    BEGINNER = "beginner"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"
    MASTER = "master"


class PuzzleGenerationSource(str, Enum):
    AI_GENERATED = "ai_generated"
    TEMPLATE_BASED = "template_based"
    HYBRID = "hybrid"
    MANUAL = "manual"
    WEB_SOURCED = "web_sourced"


# =============================================================================
# Base Schemas
# =============================================================================

class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class TimestampMixin(BaseModel):
    created_at: datetime
    updated_at: datetime


class IDMixin(BaseModel):
    id: UUID


# =============================================================================
# Authentication Schemas
# =============================================================================

class Token(BaseSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(BaseSchema):
    sub: str
    email: str
    name: str
    role: UserRole
    exp: int
    type: str


class LoginRequest(BaseSchema):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class LoginResponse(BaseSchema):
    user: "UserResponse"
    tokens: Token


class RefreshTokenRequest(BaseSchema):
    refresh_token: str


class ChangePasswordRequest(BaseSchema):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


# =============================================================================
# User Schemas
# =============================================================================

class UserBase(BaseSchema):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    role: UserRole = UserRole.TEACHER
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class UserUpdate(BaseSchema):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase, IDMixin, TimestampMixin):
    is_verified: bool
    last_login_at: Optional[datetime] = None


class UserListResponse(BaseSchema):
    users: List[UserResponse]
    total: int
    page: int
    page_size: int


# =============================================================================
# Campaign Schemas
# =============================================================================

class CampaignBase(BaseSchema):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    theme: str = Field(..., min_length=1, max_length=255)
    theme_context: Optional[str] = None
    mathematics_categories: List[str] = Field(default_factory=list)
    target_grade: Optional[str] = Field(None, max_length=50)
    language: str = Field(default="en", max_length=10)
    number_of_questions: int = Field(..., ge=1, le=100)
    difficulty_level: int = Field(..., ge=1, le=10)
    mixed_difficulty: bool = False
    duration_minutes: Optional[int] = Field(None, ge=1, le=1440)
    submission_deadline: Optional[datetime] = None
    marks_per_question: int = Field(default=5, ge=1, le=100)
    instructions: Optional[str] = None

    # Advanced settings
    min_marks: Optional[int] = Field(None, ge=1)
    max_marks: Optional[int] = Field(None, ge=1)
    question_types: List[str] = Field(default_factory=list)
    negative_marking: bool = False
    calculator_allowed: bool = False
    hints_enabled: bool = True
    explanations_enabled: bool = True
    random_question_order: bool = False
    random_answer_order: bool = False
    resubmission_allowed: bool = False
    max_resubmissions: int = Field(default=0, ge=0, le=10)


class CampaignCreate(CampaignBase):
    pass


class CampaignUpdate(BaseSchema):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    theme: Optional[str] = Field(None, min_length=1, max_length=255)
    theme_context: Optional[str] = None
    mathematics_categories: Optional[List[str]] = None
    target_grade: Optional[str] = Field(None, max_length=50)
    language: Optional[str] = Field(None, max_length=10)
    number_of_questions: Optional[int] = Field(None, ge=1, le=100)
    difficulty_level: Optional[int] = Field(None, ge=1, le=10)
    mixed_difficulty: Optional[bool] = None
    duration_minutes: Optional[int] = Field(None, ge=1, le=1440)
    submission_deadline: Optional[datetime] = None
    marks_per_question: Optional[int] = Field(None, ge=1, le=100)
    instructions: Optional[str] = None
    min_marks: Optional[int] = Field(None, ge=1)
    max_marks: Optional[int] = Field(None, ge=1)
    question_types: Optional[List[str]] = None
    negative_marking: Optional[bool] = None
    calculator_allowed: Optional[bool] = None
    hints_enabled: Optional[bool] = None
    explanations_enabled: Optional[bool] = None
    random_question_order: Optional[bool] = None
    random_answer_order: Optional[bool] = None
    resubmission_allowed: Optional[bool] = None
    max_resubmissions: Optional[int] = Field(None, ge=0, le=10)
    status: Optional[CampaignStatus] = None


class CampaignResponse(CampaignBase, IDMixin, TimestampMixin):
    status: CampaignStatus
    creator_id: UUID
    published_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    questions_count: int = 0
    submissions_count: int = 0
    approved_questions_count: int = 0


class CampaignListResponse(BaseSchema):
    campaigns: List[CampaignResponse]
    total: int
    page: int
    page_size: int


class CampaignStats(BaseSchema):
    total_campaigns: int
    active_campaigns: int
    draft_campaigns: int
    total_questions_generated: int
    total_verified_participants: int
    total_submissions: int
    average_score: Optional[float] = None
    overall_completion_rate: Optional[float] = None


# =============================================================================
# Question Schemas
# =============================================================================

class QuestionChoice(BaseSchema):
    label: str = Field(..., min_length=1)
    text: str = Field(..., min_length=1)
    is_correct: bool = False


class QuestionData(BaseSchema):
    choices: List[QuestionChoice] = Field(default_factory=list)
    variables: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class QuestionBase(BaseSchema):
    category: str = Field(..., min_length=1, max_length=100)
    difficulty: int = Field(..., ge=1, le=10)
    question_type: QuestionType
    question_text: str = Field(..., min_length=1)
    question_data: QuestionData = Field(default_factory=QuestionData)
    correct_answer: str = Field(..., min_length=1)
    answer_type: AnswerType
    solution_steps: List[str] = Field(default_factory=list)
    explanation: Optional[str] = None
    marks: int = Field(default=5, ge=1, le=100)

    # Puzzle-specific fields
    puzzle_category: Optional[PuzzleCategory] = None
    puzzle_difficulty: Optional[PuzzleDifficulty] = None
    generation_source: PuzzleGenerationSource = PuzzleGenerationSource.AI_GENERATED
    puzzle_state: Dict[str, Any] = Field(default_factory=dict)
    puzzle_solution: Dict[str, Any] = Field(default_factory=dict)
    theme_adaptation: Optional[Dict[str, Any]] = None
    themed_elements: Optional[Dict[str, Any]] = None
    validation_details: Optional[Dict[str, Any]] = None
    generation_metadata: Optional[Dict[str, Any]] = None


class QuestionCreate(QuestionBase):
    campaign_id: UUID
    question_number: int = Field(..., ge=1)
    puzzle_config_id: Optional[UUID] = None
    puzzle_template_id: Optional[UUID] = None


class QuestionUpdate(BaseSchema):
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    difficulty: Optional[int] = Field(None, ge=1, le=10)
    question_type: Optional[QuestionType] = None
    question_text: Optional[str] = Field(None, min_length=1)
    question_data: Optional[QuestionData] = None
    correct_answer: Optional[str] = Field(None, min_length=1)
    answer_type: Optional[AnswerType] = None
    solution_steps: Optional[List[str]] = None
    explanation: Optional[str] = None
    marks: Optional[int] = Field(None, ge=1, le=100)
    status: Optional[QuestionStatus] = None
    puzzle_category: Optional[PuzzleCategory] = None
    puzzle_difficulty: Optional[PuzzleDifficulty] = None
    puzzle_state: Optional[Dict[str, Any]] = None
    puzzle_solution: Optional[Dict[str, Any]] = None
    theme_adaptation: Optional[Dict[str, Any]] = None
    themed_elements: Optional[Dict[str, Any]] = None
    validation_details: Optional[Dict[str, Any]] = None
    generation_metadata: Optional[Dict[str, Any]] = None


class QuestionResponse(QuestionBase, IDMixin, TimestampMixin):
    campaign_id: UUID
    question_number: int
    status: QuestionStatus
    validated: bool
    validation_notes: Optional[str] = None
    validation_details: Optional[Dict[str, Any]] = None
    generated_by_provider: Optional[AIProvider] = None
    generated_by_model: Optional[str] = None
    approved_by: Optional[UUID] = None
    approved_at: Optional[datetime] = None
    puzzle_config_id: Optional[UUID] = None
    puzzle_template_id: Optional[UUID] = None


class QuestionVersionResponse(BaseSchema):
    id: UUID
    question_id: UUID
    version_number: int
    question_text: str
    correct_answer: str
    changed_by: UUID
    change_reason: Optional[str] = None
    created_at: datetime


class BulkQuestionAction(BaseSchema):
    question_ids: List[UUID]
    action: Literal["approve", "reject", "regenerate", "delete"]


class QuestionGenerationRequest(BaseSchema):
    campaign_id: UUID
    regenerate_all: bool = False
    specific_question_numbers: Optional[List[int]] = None
    custom_prompt: Optional[str] = None


class QuestionGenerationResponse(BaseSchema):
    questions: List[QuestionResponse]
    ai_request_id: UUID
    provider_used: AIProvider
    model_used: str
    validation_results: List["ValidationResult"]


# =============================================================================
# Math Validation Schemas
# =============================================================================

class ValidationResult(BaseSchema):
    question_id: Optional[UUID] = None
    question_number: int
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    validated_answer: Optional[str] = None
    validated_steps: List[str] = Field(default_factory=list)


class MathValidationRequest(BaseSchema):
    question_text: str
    correct_answer: str
    answer_type: AnswerType
    solution_steps: List[str] = Field(default_factory=list)
    question_data: QuestionData = Field(default_factory=QuestionData)


# =============================================================================
# Theme Schemas
# =============================================================================

class ThemeBase(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    display_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    context: Optional[str] = None
    storyline: Optional[str] = None
    characters: List[str] = Field(default_factory=list)
    visual_style: Optional[str] = None
    vocabulary: List[str] = Field(default_factory=list)
    math_storytelling_hints: List[str] = Field(default_factory=list)
    color_palette: Optional[Dict[str, str]] = None


class ThemeCreate(ThemeBase):
    is_custom: bool = True


class ThemeUpdate(BaseSchema):
    display_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    context: Optional[str] = None
    storyline: Optional[str] = None
    characters: Optional[List[str]] = None
    visual_style: Optional[str] = None
    vocabulary: Optional[List[str]] = None
    math_storytelling_hints: Optional[List[str]] = None
    color_palette: Optional[Dict[str, str]] = None
    is_active: Optional[bool] = None


class ThemeResponse(ThemeBase, IDMixin, TimestampMixin):
    is_custom: bool
    is_active: bool
    created_by: Optional[UUID] = None


# =============================================================================
# Poster Schemas
# =============================================================================

class PosterDesignConfig(BaseSchema):
    color_palette: Optional[Dict[str, str]] = None
    typography: Optional[Dict[str, Any]] = None
    background: Optional[str] = None
    decorative_elements: Optional[List[Dict[str, Any]]] = None
    illustration_style: Optional[str] = None
    question_arrangement: Optional[str] = None
    qr_placement: Optional[str] = None
    institutional_branding: Optional[Dict[str, Any]] = None
    footer_text: Optional[str] = None


class PosterBase(BaseSchema):
    title: str = Field(..., min_length=1, max_length=255)
    mode: PosterMode = PosterMode.CHALLENGE
    template_id: Optional[UUID] = None
    design_config: PosterDesignConfig = Field(default_factory=PosterDesignConfig)
    print_size: PrintSize = PrintSize.A4_PORTRAIT
    custom_width_mm: Optional[float] = Field(None, gt=0, le=1000)
    custom_height_mm: Optional[float] = Field(None, gt=0, le=1000)

    # New fields for enhanced poster features
    background_image_id: Optional[UUID] = None
    qr_corner: Optional[str] = Field(None, pattern="^(top-left|top-right|bottom-left|bottom-right)$")
    qr_size_percent: Optional[float] = Field(None, gt=0, le=50)
    qr_margin_percent: Optional[float] = Field(None, ge=0, le=10)
    qr_design: Optional[Dict[str, Any]] = None
    puzzle_preview_data: Optional[Dict[str, Any]] = None
    show_puzzle_preview: bool = False
    background_attribution: Optional[str] = None


class PosterCreate(PosterBase):
    campaign_id: UUID


class PosterUpdate(BaseSchema):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    mode: Optional[PosterMode] = None
    template_id: Optional[UUID] = None
    design_config: Optional[PosterDesignConfig] = None
    print_size: Optional[PrintSize] = None
    custom_width_mm: Optional[float] = Field(None, gt=0, le=1000)
    custom_height_mm: Optional[float] = Field(None, gt=0, le=1000)
    background_image_id: Optional[UUID] = None
    qr_corner: Optional[str] = Field(None, pattern="^(top-left|top-right|bottom-left|bottom-right)$")
    qr_size_percent: Optional[float] = Field(None, gt=0, le=50)
    qr_margin_percent: Optional[float] = Field(None, ge=0, le=10)
    qr_design: Optional[Dict[str, Any]] = None
    puzzle_preview_data: Optional[Dict[str, Any]] = None
    show_puzzle_preview: Optional[bool] = None
    background_attribution: Optional[str] = None


class PosterResponse(PosterBase, IDMixin, TimestampMixin):
    campaign_id: UUID
    latex_source: Optional[str] = None
    pdf_path: Optional[str] = None
    png_path: Optional[str] = None
    generated_by: UUID
    background_image_id: Optional[UUID] = None
    qr_corner: Optional[str] = None
    qr_size_percent: Optional[float] = None
    qr_margin_percent: Optional[float] = None
    qr_design: Optional[Dict[str, Any]] = None
    puzzle_preview_data: Optional[Dict[str, Any]] = None
    show_puzzle_preview: bool = False
    background_attribution: Optional[str] = None


class PosterExportRequest(BaseSchema):
    format: PosterFormat
    poster_id: UUID


class PosterTemplateBase(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    mode: PosterMode
    latex_template: str
    default_color_palette: Optional[Dict[str, str]] = None
    default_typography: Optional[Dict[str, Any]] = None
    placeholder_config: Optional[Dict[str, Any]] = None


class PosterTemplateCreate(PosterTemplateBase):
    pass


class PosterTemplateUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    default_color_palette: Optional[Dict[str, str]] = None
    default_typography: Optional[Dict[str, Any]] = None
    placeholder_config: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class PosterTemplateResponse(PosterTemplateBase, IDMixin, TimestampMixin):
    is_system: bool
    is_active: bool
    created_by: Optional[UUID] = None


# =============================================================================
# QR Code Schemas
# =============================================================================

class QRTokenResponse(BaseSchema):
    id: UUID
    campaign_id: UUID
    token: str
    qr_url: str
    is_active: bool
    expires_at: Optional[datetime] = None
    scan_count: int
    last_scanned_at: Optional[datetime] = None
    created_at: datetime
    revoked_at: Optional[datetime] = None

    # QR Code customization
    qr_design: Optional[Dict[str, Any]] = None
    qr_corner_placement: Optional[str] = None
    qr_size_percent: Optional[float] = None
    qr_margin_percent: Optional[float] = None
    qr_background_image_id: Optional[UUID] = None


class QRCodeExportRequest(BaseSchema):
    campaign_id: UUID
    format: Literal["png", "svg"] = "png"
    size: int = Field(default=300, ge=100, le=1000)
    border: int = Field(default=4, ge=0, le=20)
    error_correction: Literal["L", "M", "Q", "H"] = "M"
    qr_corner: Optional[str] = Field(None, pattern="^(top-left|top-right|bottom-left|bottom-right)$")
    qr_size_percent: Optional[float] = Field(None, gt=0, le=50)
    qr_margin_percent: Optional[float] = Field(None, ge=0, le=10)
    qr_design: Optional[Dict[str, Any]] = None
    background_image_id: Optional[UUID] = None


# =============================================================================
# Student Schemas
# =============================================================================

class StudentResponse(BaseSchema):
    id: UUID
    email: EmailStr
    email_domain: str
    full_name: Optional[str] = None
    display_name: Optional[str] = None
    is_verified: bool
    verified_at: Optional[datetime] = None
    created_at: datetime


class EmailVerificationRequest(BaseSchema):
    email: EmailStr
    campaign_token: Optional[str] = None


class OTPVerificationRequest(BaseSchema):
    email: EmailStr
    otp: str = Field(..., min_length=4, max_length=8, pattern=r"^\d+$")
    campaign_token: Optional[str] = None


class OTPResponse(BaseSchema):
    success: bool
    message: str
    verification_id: Optional[UUID] = None
    expires_at: Optional[datetime] = None


# =============================================================================
# Submission Schemas
# =============================================================================

class SubmissionAnswerRequest(BaseSchema):
    question_id: UUID
    answer: str


class SubmissionCreate(BaseSchema):
    campaign_token: str
    email: str = Field(..., min_length=1, max_length=255)
    answers: List[SubmissionAnswerRequest]
    time_taken_seconds: Optional[int] = None


class SubmissionAnswerResponse(BaseSchema):
    id: UUID
    question_id: UUID
    question_number: int
    question_text: str
    answer: str
    is_correct: Optional[bool] = None
    marks_awarded: int
    max_marks: int
    evaluation_details: Optional[Dict[str, Any]] = None


class SubmissionResponse(BaseSchema):
    id: UUID
    campaign_id: UUID
    campaign_title: str
    student_id: UUID
    attempt_number: int
    status: SubmissionStatus
    score: Optional[int] = None
    max_score: Optional[int] = None
    percentage: Optional[float] = None
    submitted_at: Optional[datetime] = None
    evaluated_at: Optional[datetime] = None
    time_taken_seconds: Optional[int] = None
    answers: List[SubmissionAnswerResponse] = Field(default_factory=list)


class SubmissionListResponse(BaseSchema):
    submissions: List[SubmissionResponse]
    total: int
    page: int
    page_size: int


class SubmissionFilter(BaseSchema):
    campaign_id: Optional[UUID] = None
    student_email: Optional[str] = None
    score_min: Optional[int] = None
    score_max: Optional[int] = None
    difficulty: Optional[int] = None
    status: Optional[SubmissionStatus] = None
    submitted_after: Optional[datetime] = None
    submitted_before: Optional[datetime] = None


# =============================================================================
# Analytics Schemas
# =============================================================================

class CampaignAnalytics(BaseSchema):
    campaign_id: UUID
    campaign_title: str
    total_participants: int
    unique_students: int
    completion_rate: float
    average_score: float
    highest_score: int
    lowest_score: int
    score_distribution: Dict[str, int]
    question_correctness: List[Dict[str, Any]]
    category_performance: List[Dict[str, Any]]
    difficulty_performance: List[Dict[str, Any]]
    daily_submissions: List[Dict[str, Any]]


class OverviewAnalytics(BaseSchema):
    total_campaigns: int
    active_campaigns: int
    total_questions: int
    total_students: int
    total_submissions: int
    average_score: float
    completion_rate: float
    daily_submissions: List[Dict[str, int]]
    theme_popularity: List[Dict[str, Any]]
    difficulty_distribution: List[Dict[str, Any]]
    score_distribution: List[Dict[str, int]]


class LeaderboardEntry(BaseSchema):
    rank: int
    student_id: UUID
    display_name: str
    score: int
    max_score: int
    percentage: float
    completion_time_seconds: Optional[int] = None
    submitted_at: datetime


class LeaderboardResponse(BaseSchema):
    campaign_id: UUID
    campaign_title: str
    entries: List[LeaderboardEntry]


# =============================================================================
# AI Configuration Schemas
# =============================================================================

class AIProviderConfig(BaseSchema):
    provider: AIProvider
    enabled: bool
    api_key: Optional[str] = None  # Masked in responses
    model: str
    base_url: Optional[str] = None
    timeout: int
    max_retries: int
    status: Literal["connected", "disconnected", "error", "unknown"] = "unknown"
    last_tested: Optional[datetime] = None
    error_message: Optional[str] = None


class AIConfigRequest(BaseSchema):
    primary_provider: AIProvider
    fallback_provider: AIProvider
    enable_fallback: bool
    openrouter: Optional[AIProviderConfig] = None
    anthropic: Optional[AIProviderConfig] = None


class AIConfigResponse(BaseSchema):
    primary_provider: AIProvider
    fallback_provider: AIProvider
    enable_fallback: bool
    openrouter: AIProviderConfig
    anthropic: AIProviderConfig
    request_timeout: int
    max_tokens: int
    temperature: float


class AITestRequest(BaseSchema):
    provider: AIProvider
    model: Optional[str] = None
    test_prompt: Optional[str] = None


class AITestResponse(BaseSchema):
    success: bool
    provider: AIProvider
    model: str
    response_time_ms: int
    test_response: Optional[str] = None
    error: Optional[str] = None


class AIUsageStats(BaseSchema):
    provider: AIProvider
    model: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    fallback_activations: int
    total_tokens: int
    estimated_cost: float
    avg_response_time_ms: float


# =============================================================================
# System Settings Schemas
# =============================================================================

class SystemSettingResponse(BaseSchema):
    id: UUID
    key: str
    value: str
    value_type: str
    description: Optional[str] = None
    is_public: bool
    category: str
    updated_at: datetime


class SystemSettingUpdate(BaseSchema):
    value: str
    description: Optional[str] = None


# =============================================================================
# Audit Log Schemas
# =============================================================================

class AuditLogResponse(BaseSchema):
    id: UUID
    user_id: Optional[UUID] = None
    user_email: Optional[str] = None
    action: AuditAction
    resource_type: str
    resource_id: Optional[str] = None
    description: Optional[str] = None
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime


# =============================================================================
# Health Check Schemas
# =============================================================================

class HealthCheckResponse(BaseSchema):
    status: Literal["healthy", "degraded", "unhealthy"]
    timestamp: datetime
    version: str
    database: Literal["connected", "disconnected"]
    ai_providers: Dict[str, Literal["connected", "disconnected", "error"]]
    email: Literal["configured", "not_configured", "error"]


# =============================================================================
# Error Schemas
# =============================================================================

class ErrorResponse(BaseSchema):
    detail: str
    error_code: Optional[str] = None
    field_errors: Optional[Dict[str, List[str]]] = None


class ValidationErrorResponse(BaseSchema):
    detail: List[Dict[str, Any]]


# =============================================================================
# Pagination
# =============================================================================

class PaginationParams(BaseSchema):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: Optional[str] = None
    sort_order: Literal["asc", "desc"] = "desc"

# =============================================================================
# Pagination
# =============================================================================
# Puzzle Configuration Schemas
# =============================================================================

class PuzzleConfigBase(BaseSchema):
    puzzle_type: QuestionType
    category: PuzzleCategory
    difficulty_level: PuzzleDifficulty
    display_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    grid_config: Dict[str, Any] = Field(default_factory=dict)
    generation_params: Dict[str, Any] = Field(default_factory=dict)
    validation_rules: Dict[str, Any] = Field(default_factory=dict)
    ui_config: Dict[str, Any] = Field(default_factory=dict)
    base_score: int = Field(default=100, ge=0)
    time_bonus_enabled: bool = True
    hint_penalty: int = Field(default=10, ge=0)
    mistake_penalty: int = Field(default=5, ge=0)
    web_source_config: Optional[Dict[str, Any]] = None


class PuzzleConfigCreate(PuzzleConfigBase):
    pass


class PuzzleConfigUpdate(BaseSchema):
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    grid_config: Optional[Dict[str, Any]] = None
    generation_params: Optional[Dict[str, Any]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    ui_config: Optional[Dict[str, Any]] = None
    base_score: Optional[int] = Field(None, ge=0)
    time_bonus_enabled: Optional[bool] = None
    hint_penalty: Optional[int] = Field(None, ge=0)
    mistake_penalty: Optional[int] = Field(None, ge=0)
    web_source_config: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class PuzzleConfigResponse(PuzzleConfigBase, IDMixin, TimestampMixin):
    is_active: bool
    is_system: bool
    created_by: Optional[UUID] = None


# =============================================================================
# Puzzle Template Schemas
# =============================================================================

class PuzzleTemplateBase(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    display_name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    puzzle_type: QuestionType
    category: PuzzleCategory
    difficulty_level: PuzzleDifficulty
    template_data: Dict[str, Any] = Field(default_factory=dict)
    theme_adaptations: Dict[str, Any] = Field(default_factory=dict)
    background_image_url: Optional[str] = Field(None, max_length=500)
    icon_url: Optional[str] = Field(None, max_length=500)
    color_scheme: Optional[Dict[str, Any]] = None
    source: PuzzleGenerationSource = PuzzleGenerationSource.TEMPLATE_BASED
    source_reference: Optional[str] = None


class PuzzleTemplateCreate(PuzzleTemplateBase):
    pass


class PuzzleTemplateUpdate(BaseSchema):
    display_name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    template_data: Optional[Dict[str, Any]] = None
    theme_adaptations: Optional[Dict[str, Any]] = None
    background_image_url: Optional[str] = Field(None, max_length=500)
    icon_url: Optional[str] = Field(None, max_length=500)
    color_scheme: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class PuzzleTemplateResponse(PuzzleTemplateBase, IDMixin, TimestampMixin):
    usage_count: int = 0
    avg_solve_time_seconds: Optional[float] = None
    avg_rating: Optional[float] = None
    is_active: bool
    is_system: bool
    created_by: Optional[UUID] = None


# =============================================================================
# Web Image Source Schemas
# =============================================================================

class WebImageSourceBase(BaseSchema):
    search_query: str = Field(..., min_length=1, max_length=500)
    theme: Optional[str] = Field(None, max_length=255)
    puzzle_type: Optional[QuestionType] = None
    image_url: str = Field(..., max_length=1000)
    width: Optional[int] = Field(None, gt=0)
    height: Optional[int] = Field(None, gt=0)
    format: Optional[str] = Field(None, max_length=20)
    source_url: Optional[str] = Field(None, max_length=1000)
    author: Optional[str] = Field(None, max_length=255)
    license: Optional[str] = Field(None, max_length=100)
    attribution_text: Optional[str] = None
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0)


class WebImageSourceCreate(WebImageSourceBase):
    pass


class WebImageSourceUpdate(BaseSchema):
    local_path: Optional[str] = Field(None, max_length=500)
    file_size: Optional[int] = None
    quality_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_approved: Optional[bool] = None


class WebImageSourceResponse(WebImageSourceBase, IDMixin, TimestampMixin):
    local_path: Optional[str] = None
    file_size: Optional[int] = None
    quality_score: float
    is_approved: bool
    usage_count: int
    approved_by: Optional[UUID] = None
    approved_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


# =============================================================================
# Campaign Version Schemas
# =============================================================================

class CampaignVersionBase(BaseSchema):
    version_number: int = Field(..., ge=1)


class CampaignVersionCreate(CampaignVersionBase):
    pass


class CampaignVersionResponse(CampaignVersionBase, IDMixin, TimestampMixin):
    campaign_id: UUID
    created_by: UUID
    questions_count: int = 0
    posters_count: int = 0
    is_current: bool = False


class CampaignVersionDetail(CampaignVersionResponse):
    title: str
    description: Optional[str] = None
    theme: str
    theme_context: Optional[str] = None
    mathematics_categories: List[str]
    target_grade: Optional[str] = None
    language: str
    number_of_questions: int
    difficulty_level: int
    mixed_difficulty: bool
    duration_minutes: Optional[int] = None
    submission_deadline: Optional[datetime] = None
    marks_per_question: int
    instructions: Optional[str] = None
    negative_marking: bool
    hints_enabled: bool
    explanations_enabled: bool
    questions_snapshot: List[dict]
    posters_snapshot: List[dict]
    qr_token_snapshot: Optional[str] = None


# =============================================================================
# Student Session Schemas
# =============================================================================

class StudentSessionStatus(str, Enum):
    ACTIVE = "active"
    SUBMITTED = "submitted"
    GRADED = "graded"
    ABANDONED = "abandoned"


class StudentSessionBase(BaseSchema):
    campaign_id: UUID
    campaign_version_id: Optional[UUID] = None
    attempt_number: int = Field(..., ge=1)


class StudentSessionCreate(StudentSessionBase):
    pass


class StudentSessionUpdate(BaseSchema):
    current_answers: Optional[Dict[str, Any]] = None
    status: Optional[StudentSessionStatus] = None
    time_spent_seconds: Optional[int] = Field(None, ge=0)


class StudentSessionResponse(StudentSessionBase, IDMixin, TimestampMixin):
    student_id: UUID
    status: StudentSessionStatus
    started_at: datetime
    submitted_at: Optional[datetime] = None
    time_spent_seconds: Optional[int] = None
    ip_address: Optional[str] = None


class StudentSessionDetail(StudentSessionResponse):
    current_answers: Dict[str, Any]


# =============================================================================
# Manual Grade Schemas
# =============================================================================

class ManualGradeBase(BaseSchema):
    original_marks: int = Field(..., ge=0)
    adjusted_marks: int = Field(..., ge=0)
    reason: str = Field(..., min_length=1, max_length=1000)


class ManualGradeCreate(ManualGradeBase):
    submission_id: UUID
    question_id: UUID


class ManualGradeUpdate(BaseSchema):
    adjusted_marks: Optional[int] = Field(None, ge=0)
    reason: Optional[str] = Field(None, min_length=1, max_length=1000)


class ManualGradeResponse(ManualGradeBase, IDMixin, TimestampMixin):
    submission_id: UUID
    question_id: UUID
    graded_by: UUID


# Forward references resolution - call after all models are defined
UserResponse.model_rebuild()
QuestionGenerationResponse.model_rebuild()
PuzzleConfigResponse.model_rebuild()
PuzzleTemplateResponse.model_rebuild()
WebImageSourceResponse.model_rebuild()


# =============================================================================
# Pagination
# =============================================================================