"""Tests for PuzzleGenerator service."""
import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.puzzle_generator import PuzzleGenerator, GeneratedPuzzle
from app.services.puzzle_validator import PuzzleValidator
from app.models import (
    Campaign, QuestionType, PuzzleCategory, PuzzleDifficulty,
    PuzzleConfig, PuzzleTemplate, PuzzleGenerationSource
)


@pytest.fixture
def mock_db():
    """Create a mock database session."""
    db = AsyncMock()
    return db


@pytest.fixture
def mock_campaign():
    """Create a mock campaign."""
    campaign = MagicMock(spec=Campaign)
    campaign.id = uuid4()
    campaign.creator_id = uuid4()
    campaign.title = "Space Math Challenge"
    campaign.theme = "Space Exploration"
    campaign.theme_context = "Navigate the cosmos with mathematics"
    campaign.difficulty_level = 5
    campaign.target_grade = "University"
    campaign.language = "English"
    campaign.marks_per_question = 10
    campaign.instructions = "Solve all puzzles"
    campaign.mathematics_categories = ["Logic", "Arithmetic"]
    campaign.number_of_questions = 5
    return campaign


@pytest.fixture
def puzzle_generator(mock_db):
    """Create PuzzleGenerator instance with mocked dependencies."""
    with patch('app.services.puzzle_generator.PuzzleConfigService') as mock_config, \
         patch('app.services.puzzle_generator.AIOrchestrator') as mock_ai, \
         patch('app.services.puzzle_generator.PuzzleValidator') as mock_validator:
        
        generator = PuzzleGenerator(mock_db)
        generator.config_service = mock_config.return_value
        generator.ai_orchestrator = mock_ai.return_value
        generator.validator = mock_validator.return_value
        return generator


class TestPuzzleGenerator:
    """Test PuzzleGenerator functionality."""

    def test_map_difficulty(self, puzzle_generator):
        """Test difficulty mapping from campaign (1-10) to PuzzleDifficulty enum."""
        assert puzzle_generator._map_difficulty(1) == PuzzleDifficulty.BEGINNER
        assert puzzle_generator._map_difficulty(2) == PuzzleDifficulty.BEGINNER
        assert puzzle_generator._map_difficulty(3) == PuzzleDifficulty.EASY
        assert puzzle_generator._map_difficulty(4) == PuzzleDifficulty.EASY
        assert puzzle_generator._map_difficulty(5) == PuzzleDifficulty.MEDIUM
        assert puzzle_generator._map_difficulty(6) == PuzzleDifficulty.MEDIUM
        assert puzzle_generator._map_difficulty(7) == PuzzleDifficulty.HARD
        assert puzzle_generator._map_difficulty(8) == PuzzleDifficulty.HARD
        assert puzzle_generator._map_difficulty(9) == PuzzleDifficulty.EXPERT
        assert puzzle_generator._map_difficulty(10) == PuzzleDifficulty.EXPERT

    @pytest.mark.asyncio
    async def test_generate_sudoku_algorithmically(self, puzzle_generator, mock_campaign):
        """Test algorithmic Sudoku generation."""
        puzzle = await puzzle_generator._generate_sudoku(mock_campaign, None)
        
        assert puzzle is not None
        assert puzzle.question_type == QuestionType.SUDOKU
        assert puzzle.puzzle_category == "Logic"
        assert "grid" in puzzle.question_data
        assert puzzle.question_data["size"] == 9
        assert puzzle.correct_answer is not None
        assert puzzle.puzzle_solution["grid"] is not None
        assert puzzle.theme_adaptation["theme"] == "Space Exploration"

    @pytest.mark.asyncio
    async def test_generate_magic_square(self, puzzle_generator, mock_campaign):
        """Test Magic Square generation."""
        puzzle = await puzzle_generator._generate_magic_square(mock_campaign, None)
        
        assert puzzle is not None
        assert puzzle.question_type == QuestionType.MAGIC_SQUARE
        assert puzzle.puzzle_category == "Arithmetic"
        assert "grid" in puzzle.question_data
        assert "magic_constant" in puzzle.question_data
        assert puzzle.question_data["magic_constant"] == 15  # 3x3 magic constant

    @pytest.mark.asyncio
    async def test_generate_number_maze(self, puzzle_generator, mock_campaign):
        """Test Number Maze generation."""
        puzzle = await puzzle_generator._generate_number_maze(mock_campaign, None)
        
        assert puzzle is not None
        assert puzzle.question_type == QuestionType.NUMBER_MAZE
        assert "grid" in puzzle.question_data
        assert "rule" in puzzle.question_data
        assert "path" in puzzle.puzzle_solution

    @pytest.mark.asyncio
    async def test_generate_math_riddle(self, puzzle_generator, mock_campaign):
        """Test Math Riddle generation."""
        puzzle = await puzzle_generator._generate_math_riddle(mock_campaign, None)
        
        assert puzzle is not None
        assert puzzle.question_type == QuestionType.MATH_RIDDLE
        assert puzzle.puzzle_category == "Word"
        assert "variables" in puzzle.question_data

    @pytest.mark.asyncio
    async def test_generate_mini_game(self, puzzle_generator, mock_campaign):
        """Test Mini Game generation."""
        puzzle = await puzzle_generator._generate_mini_game(mock_campaign, None)
        
        assert puzzle is not None
        assert puzzle.question_type == QuestionType.MINI_GAME
        assert puzzle.puzzle_category == "Interactive"
        assert "game_config" in puzzle.question_data

    def test_generate_sudoku_solution(self, puzzle_generator):
        """Test Sudoku solution generation produces valid grid."""
        solution = puzzle_generator._generate_sudoku_solution(9)
        
        assert len(solution) == 9
        assert all(len(row) == 9 for row in solution)
        
        # Check rows contain 1-9
        for row in solution:
            assert set(row) == set(range(1, 10))
        
        # Check columns contain 1-9
        for c in range(9):
            assert set(solution[r][c] for r in range(9)) == set(range(1, 10))
        
        # Check 3x3 subgrids
        for sr in range(0, 9, 3):
            for sc in range(0, 9, 3):
                vals = []
                for r in range(sr, sr + 3):
                    for c in range(sc, sc + 3):
                        vals.append(solution[r][c])
                assert set(vals) == set(range(1, 10))

    def test_magic_square_solution(self, puzzle_generator):
        """Test Magic Square solution for odd sizes."""
        for size in [3, 5, 7]:
            solution = puzzle_generator._generate_magic_square_solution(size)
            assert len(solution) == size
            assert all(len(row) == size for row in solution)
            
            # Check all numbers 1..n² present
            all_nums = [solution[r][c] for r in range(size) for c in range(size)]
            assert set(all_nums) == set(range(1, size * size + 1))
            
            # Check magic constant
            magic_constant = size * (size * size + 1) // 2
            for row in solution:
                assert sum(row) == magic_constant
            for c in range(size):
                assert sum(solution[r][c] for r in range(size)) == magic_constant
            assert sum(solution[i][i] for i in range(size)) == magic_constant
            assert sum(solution[i][size - 1 - i] for i in range(size)) == magic_constant

    @pytest.mark.asyncio
    async def test_select_puzzle_types(self, puzzle_generator, mock_campaign):
        """Test puzzle type selection based on campaign categories."""
        types = puzzle_generator._select_puzzle_types(mock_campaign, 5)
        
        assert len(types) == 5
        # Should include Logic and Arithmetic category puzzles
        assert any(t in [QuestionType.SUDOKU, QuestionType.KENKEN, QuestionType.KAKURO, QuestionType.LOGIC_GRID] for t in types)

    def test_apply_theme(self, puzzle_generator, mock_campaign):
        """Test theme application to puzzle."""
        puzzle = GeneratedPuzzle(
            question_type=QuestionType.SUDOKU,
            puzzle_category="Logic",
            puzzle_difficulty=PuzzleDifficulty.MEDIUM,
            question_text="Test",
            question_data={},
            correct_answer="[]",
            answer_type="json",
            solution_steps=[],
            explanation="",
            marks=10,
            puzzle_state={},
            puzzle_solution={},
        )
        
        themed = puzzle_generator._apply_theme(puzzle, mock_campaign)
        
        assert themed.theme_adaptation["theme"] == "Space Exploration"
        assert themed.theme_adaptation["campaign_title"] == "Space Math Challenge"
        assert "numbers" in themed.themed_elements
        assert themed.themed_elements["numbers"] == "star coordinates"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
