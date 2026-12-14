"""Tests for PosterGenerator service."""
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, AsyncMock, mock_open
from io import BytesIO

from app.services.poster_generator import PosterGenerator
from app.models import Poster, PosterMode, Campaign, Question, QuestionType, QuestionStatus


@pytest.fixture
def poster_generator(tmp_path):
    """Create PosterGenerator with mocked settings."""
    with patch('app.services.poster_generator.get_settings') as mock_settings:
        mock_settings.return_value.LATEX_TEMPLATE_DIR = str(tmp_path / "templates")
        mock_settings.return_value.POSTER_OUTPUT_DIR = str(tmp_path / "output")
        mock_settings.return_value.POSTER_QR_DIR = str(tmp_path / "qr")
        mock_settings.return_value.INSTITUTION_NAME = "Test University"
        mock_settings.return_value.INSTITUTION_LOGO_URL = "https://example.com/logo.png"
        mock_settings.return_value.LATEX_COMPILER = "pdflatex"
        mock_settings.return_value.LATEX_COMPILE_TIMEOUT = 60
        
        gen = PosterGenerator()
        return gen


@pytest.fixture
def sample_campaign():
    """Create sample campaign."""
    campaign = MagicMock(spec=Campaign)
    campaign.id = "campaign_123"
    campaign.title = "Space Math Challenge"
    campaign.theme = "Space Exploration"
    campaign.description = "Explore the cosmos through mathematics"
    campaign.instructions = "Solve all puzzles to win"
    campaign.qr_url = "https://thememath.example.com/campaign_123"
    return campaign


@pytest.fixture
def sample_poster():
    """Create sample poster."""
    poster = MagicMock(spec=Poster)
    poster.id = "poster_456"
    poster.mode = PosterMode.CHALLENGE
    poster.template_id = None
    poster.template = None
    poster.footer_text = "Organized by Test University"
    poster.color_palette = None
    poster.typography = None
    poster.print_size = MagicMock()
    poster.print_size.value = "A4"
    poster.custom_width_mm = None
    poster.custom_height_mm = None
    poster.qr_corner = "bottom-right"
    poster.qr_size_percent = 15.0
    poster.qr_margin_percent = 2.0
    poster.qr_design = {}
    poster.background_image_id = None
    poster.background_attribution = None
    poster.show_puzzle_preview = True
    poster.puzzle_preview_data = None
    return poster


@pytest.fixture
def sample_questions():
    """Create sample questions."""
    questions = []
    
    for i, (qtype, text) in enumerate([
        (QuestionType.SUDOKU, "Complete this Space Sudoku"),
        (QuestionType.MAGIC_SQUARE, "Complete the Magic Square"),
        (QuestionType.KENKEN, "Solve the KenKen puzzle"),
    ], 1):
        q = MagicMock(spec=Question)
        q.id = f"q{i}"
        q.question_number = i
        q.question_text = text
        q.marks = 10
        q.difficulty = 5
        q.category = "Logic"
        q.question_type = qtype
        q.question_data = {"grid": [[0]*9 for _ in range(9)] if qtype == QuestionType.SUDOKU else [[0]*3 for _ in range(3)]}
        q.status = QuestionStatus.APPROVED
        q.theme_adaptation = {"theme": "Space Exploration"}
        questions.append(q)
    
    return questions


class TestPosterGenerator:
    """Test PosterGenerator functionality."""

    def test_escape_latex(self, poster_generator):
        """Test LaTeX escaping."""
        test_cases = {
            "Hello & World": "Hello \\& World",
            "100%": "100\\%",
            "$50": "\\$50",
            "#1": "\\#1",
            "a_b": "a\\_b",
            "{test}": "\\{test\\}",
            "~tilde": "\\textasciitilde{}tilde",
            "^caret": "\\textasciicircum{}caret",
            "\\backslash": "\\textbackslash{}backslash",
        }
        
        for input_text, expected in test_cases.items():
            result = poster_generator._escape_latex(input_text)
            assert result == expected, f"Failed for {input_text}: got {result}, expected {expected}"

    def test_get_default_palette(self, poster_generator):
        """Test default color palette."""
        palette = poster_generator._get_default_palette()
        
        assert "primary" in palette
        assert "secondary" in palette
        assert "accent" in palette
        assert "background" in palette
        assert "text" in palette
        assert "light" in palette

    def test_get_default_typography(self, poster_generator):
        """Test default typography."""
        typo = poster_generator._get_default_typography()
        
        assert "title_font" in typo
        assert "heading_font" in typo
        assert "body_font" in typo
        assert "question_font" in typo

    def test_build_context_challenge_mode(self, poster_generator, sample_poster, sample_campaign, sample_questions):
        """Test context building for challenge mode."""
        sample_poster.mode = PosterMode.CHALLENGE
        
        context = poster_generator._build_context(sample_poster, sample_campaign, sample_questions, "qr.png")
        
        assert context["campaign"] == sample_campaign
        assert context["poster"] == sample_poster
        assert context["qr_code_path"] == "qr.png"
        assert context["institution_name"] == "Test University"
        assert len(context["questions"]) == 3  # Challenge shows max 3
        assert context["safe_description"] == "Explore the cosmos through mathematics"
        assert context["safe_instructions"] == "Solve all puzzles to win"

    def test_build_context_full_puzzle_sheet(self, poster_generator, sample_poster, sample_campaign, sample_questions):
        """Test context for full puzzle sheet mode."""
        sample_poster.mode = PosterMode.FULL_PUZZLE_SHEET
        
        context = poster_generator._build_context(sample_poster, sample_campaign, sample_questions, "qr.png")
        
        assert len(context["questions"]) == 3  # All questions

    def test_build_context_qr_config(self, poster_generator, sample_poster, sample_campaign, sample_questions):
        """Test QR configuration in context."""
        sample_poster.qr_corner = "top-left"
        sample_poster.qr_size_percent = 20.0
        sample_poster.qr_margin_percent = 5.0
        sample_poster.qr_design = {"logo": "center"}
        
        context = poster_generator._build_context(sample_poster, sample_campaign, sample_questions, "qr.png")
        
        assert context["qr_corner"] == "top-left"
        assert context["qr_size_percent"] == 20.0
        assert context["qr_margin_percent"] == 5.0
        assert context["qr_design"] == {"logo": "center"}

    @patch('app.services.poster_generator.Environment.get_template')
    def test_render_latex_with_template(self, mock_get_template, poster_generator, sample_poster, sample_campaign, sample_questions):
        """Test LaTeX rendering with template."""
        mock_template = MagicMock()
        mock_template.render.return_value = "\\documentclass{article}...content..."
        mock_get_template.return_value = mock_template
        
        context = {"test": "value"}
        result = poster_generator._render_latex(sample_poster, context)
        
        assert result == "\\documentclass{article}...content..."
        mock_template.render.assert_called_once_with(**context)

    def test_render_latex_builtin_fallback(self, poster_generator, sample_poster, sample_campaign, sample_questions):
        """Test built-in template fallback."""
        # Make get_template raise exception
        with patch.object(poster_generator.jinja_env, 'get_template', side_effect=Exception("Not found")):
            context = {
                "color_palette": poster_generator._get_default_palette(),
                "campaign": sample_campaign,
                "questions": [],
                "safe_description": "",
                "safe_instructions": "",
                "footer_text": "",
                "qr_code_path": None,
            }
            result = poster_generator._render_latex(sample_poster, context)

            assert "\\documentclass" in result
            assert sample_campaign.title in result

    @patch('app.services.poster_generator.subprocess.run')
    def test_compile_latex_to_pdf_success(self, mock_run, poster_generator, tmp_path):
        """Test successful LaTeX to PDF compilation."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result

        latex_path = tmp_path / "test.tex"
        latex_path.write_text("\\documentclass{article}\\begin{document}Test\\end{document}")

        # Create the expected PDF output (since pdflatex is mocked)
        pdf_path = latex_path.with_suffix(".pdf")
        pdf_path.write_bytes(b"%PDF-1.4 mock")

        result = poster_generator._compile_latex_to_pdf(latex_path)

        assert result == pdf_path
        assert mock_run.call_count == 2  # Run twice for references

    @patch('app.services.poster_generator.subprocess.run')
    def test_compile_latex_to_pdf_failure(self, mock_run, poster_generator, tmp_path):
        """Test PDF compilation failure."""
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "LaTeX error"
        mock_run.return_value = mock_result
        
        latex_path = tmp_path / "test.tex"
        latex_path.write_text("\\documentclass{article}\\begin{document}Test\\end{document}")
        
        pdf_path = poster_generator._compile_latex_to_pdf(latex_path)
        
        assert pdf_path is None

    @patch('app.services.poster_generator.subprocess.run')
    def test_compile_latex_timeout(self, mock_run, poster_generator, tmp_path):
        """Test PDF compilation timeout."""
        import subprocess
        mock_run.side_effect = subprocess.TimeoutExpired("pdflatex", 60)
        
        latex_path = tmp_path / "test.tex"
        latex_path.write_text("\\documentclass{article}\\begin{document}Test\\end{document}")
        
        pdf_path = poster_generator._compile_latex_to_pdf(latex_path)
        
        assert pdf_path is None

    @patch('app.services.poster_generator.subprocess.run')
    def test_pdf_to_png_pdftoppm(self, mock_run, poster_generator, tmp_path):
        """Test PDF to PNG conversion with pdftoppm."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 test")
        
        # Mock the output file creation
        def create_png(*args, **kwargs):
            png_path = pdf_path.with_suffix(".png")
            png_path.write_bytes(b"PNG data")
            return mock_result
        
        mock_run.side_effect = create_png
        
        png_path = poster_generator._pdf_to_png(pdf_path)
        
        assert png_path == pdf_path.with_suffix(".png")

    @patch('app.services.poster_generator.subprocess.run')
    def test_pdf_to_png_imagemagick_fallback(self, mock_run, poster_generator, tmp_path):
        """Test PDF to PNG fallback to ImageMagick."""
        # First call (pdftoppm) fails
        mock_result1 = MagicMock()
        mock_result1.returncode = 1
        # Second call (convert) succeeds
        mock_result2 = MagicMock()
        mock_result2.returncode = 0
        
        def side_effect(*args, **kwargs):
            if args[0][0] == "pdftoppm":
                return mock_result1
            else:
                png_path = tmp_path / "test.png"
                png_path.write_bytes(b"PNG data")
                return mock_result2
        
        mock_run.side_effect = side_effect
        
        pdf_path = tmp_path / "test.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 test")
        
        png_path = poster_generator._pdf_to_png(pdf_path)
        
        assert png_path == pdf_path.with_suffix(".png")
        assert mock_run.call_count == 2

    def test_sudoku_preview_latex(self, poster_generator):
        """Test Sudoku preview LaTeX generation."""
        question = MagicMock(spec=Question)
        question.question_type = QuestionType.SUDOKU
        question.question_data = {"grid": [[1, 0, 3], [0, 5, 0], [7, 0, 9]]}
        question.theme_adaptation = {"theme": "Space"}
        
        result = poster_generator._generate_puzzle_preview_latex(question)
        
        assert "Space Sudoku Preview" in result
        assert "tabular" in result
        assert "cellcolor{gray!20}" in result  # Empty cells highlighted

    def test_magic_square_preview_latex(self, poster_generator):
        """Test Magic Square preview."""
        question = MagicMock(spec=Question)
        question.question_type = QuestionType.MAGIC_SQUARE
        question.question_data = {"grid": [[8, 1, 0], [0, 5, 0], [0, 9, 2]], "magic_constant": 15}
        
        result = poster_generator._generate_puzzle_preview_latex(question)
        
        assert "Magic Square Preview" in result
        assert "Sum = 15" in result

    def test_logic_grid_preview_latex(self, poster_generator):
        """Test Logic Grid preview."""
        question = MagicMock(spec=Question)
        question.question_type = QuestionType.LOGIC_GRID
        question.question_data = {"categories": ["A", "B", "C"]}
        
        result = poster_generator._generate_puzzle_preview_latex(question)
        
        assert "Logic Grid" in result
        assert "3 categories" in result

    def test_nonogram_preview_latex(self, poster_generator):
        """Test Nonogram preview."""
        question = MagicMock(spec=Question)
        question.question_type = QuestionType.NONOGRAM
        question.question_data = {"width": 10, "height": 10}
        
        result = poster_generator._generate_puzzle_preview_latex(question)
        
        assert "Nonogram Preview" in result
        assert "10x10" in result

    def test_math_riddle_preview_latex(self, poster_generator):
        """Test Math Riddle preview."""
        question = MagicMock(spec=Question)
        question.question_type = QuestionType.MATH_RIDDLE
        question.question_text = "A short math riddle about space exploration and planets."
        
        result = poster_generator._generate_puzzle_preview_latex(question)
        
        assert "textit" in result
        assert "space exploration" in result.lower()

    def test_generic_preview_fallback(self, poster_generator):
        """Test generic preview for unknown types."""
        question = MagicMock(spec=Question)
        question.question_type = QuestionType.MINI_GAME
        question.question_text = "Play a mini game"
        
        result = poster_generator._generate_puzzle_preview_latex(question)
        
        assert "textit" in result
        assert "mini game" in result.lower()


class TestPosterGeneratorIntegration:
    """Integration tests for PosterGenerator."""

    @patch('app.services.poster_generator.PosterGenerator._compile_latex_to_pdf')
    @patch('app.services.poster_generator.PosterGenerator._pdf_to_png')
    @patch('app.services.poster_generator.PosterGenerator._render_latex')
    def test_generate_poster_all_formats(self, mock_render, mock_pdf_to_png, mock_compile, 
                                          poster_generator, sample_poster, sample_campaign, sample_questions, tmp_path):
        """Test generating poster in all formats."""
        # Mock the methods
        mock_render.return_value = "\\documentclass{article}...content..."
        mock_compile.return_value = tmp_path / "poster_poster_456.pdf"
        mock_pdf_to_png.return_value = tmp_path / "poster_poster_456.png"
        
        # Create mock PDF file
        (tmp_path / "poster_poster_456.pdf").write_bytes(b"%PDF test")
        (tmp_path / "poster_poster_456.png").write_bytes(b"PNG test")
        
        results = poster_generator.generate_poster(sample_poster, sample_campaign, sample_questions, "qr.png")
        
        assert "latex" in results
        assert "latex_path" in results
        assert "pdf_path" in results
        assert "png_path" in results
        assert results["latex"] == "\\documentclass{article}...content..."

    def test_create_default_templates(self, poster_generator, tmp_path):
        """Test creating default templates."""
        template_dir = tmp_path / "templates"
        poster_generator.template_dir = template_dir
        
        from app.services.poster_generator import create_default_templates
        create_default_templates(template_dir)
        
        assert (template_dir / "poster_challenge.tex").exists()
        assert (template_dir / "poster_full_puzzle_sheet.tex").exists()
        
        # Check content
        challenge_content = (template_dir / "poster_challenge.tex").read_text()
        assert "campaign.title" in challenge_content
        assert "qr_code_path" in challenge_content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
