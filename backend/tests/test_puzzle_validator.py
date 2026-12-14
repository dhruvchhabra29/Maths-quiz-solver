"""Tests for PuzzleValidator service."""
import pytest
from uuid import uuid4
from unittest.mock import MagicMock

from app.services.puzzle_validator import PuzzleValidator, ValidationResult
from app.models import Question, QuestionType, PuzzleConfig, PuzzleCategory, PuzzleDifficulty


@pytest.fixture
def validator():
    """Create PuzzleValidator instance."""
    return PuzzleValidator()


@pytest.fixture
def sudoku_question():
    """Create a valid Sudoku question for testing."""
    # Valid 9x9 Sudoku givens
    grid = [
        [5, 3, 0, 0, 7, 0, 0, 0, 0],
        [6, 0, 0, 1, 9, 5, 0, 0, 0],
        [0, 9, 8, 0, 0, 0, 0, 6, 0],
        [8, 0, 0, 0, 6, 0, 0, 0, 3],
        [4, 0, 0, 8, 0, 3, 0, 0, 1],
        [7, 0, 0, 0, 2, 0, 0, 0, 6],
        [0, 6, 0, 0, 0, 0, 2, 8, 0],
        [0, 0, 0, 4, 1, 9, 0, 0, 5],
        [0, 0, 0, 0, 8, 0, 0, 7, 9],
    ]
    
    solution = [
        [5, 3, 4, 6, 7, 8, 9, 1, 2],
        [6, 7, 2, 1, 9, 5, 3, 4, 8],
        [1, 9, 8, 3, 4, 2, 5, 6, 7],
        [8, 5, 9, 7, 6, 1, 4, 2, 3],
        [4, 2, 6, 8, 5, 3, 7, 9, 1],
        [7, 1, 3, 9, 2, 4, 8, 5, 6],
        [9, 6, 1, 5, 3, 7, 2, 8, 4],
        [2, 8, 7, 4, 1, 9, 6, 3, 5],
        [3, 4, 5, 2, 8, 6, 1, 7, 9],
    ]
    
    question = MagicMock(spec=Question)
    question.id = uuid4()
    question.question_type = QuestionType.SUDOKU
    question.question_data = {"grid": grid}
    question.puzzle_solution = {"grid": solution}
    question.correct_answer = str(solution)
    question.category = "Logic"
    question.difficulty = 5
    return question


@pytest.fixture
def kenken_question():
    """Create a valid KenKen question for testing."""
    grid = [
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
    ]
    
    cages = [
        {"cells": [[0, 0], [0, 1]], "target": 3, "operation": "+"},
        {"cells": [[0, 2], [1, 2]], "target": 2, "operation": "÷"},
        {"cells": [[0, 3], [1, 3]], "target": 7, "operation": "+"},
        {"cells": [[1, 0], [2, 0]], "target": 7, "operation": "+"},
        {"cells": [[1, 1], [2, 1]], "target": 4, "operation": "+"},
        {"cells": [[2, 2], [2, 3]], "target": 2, "operation": "÷"},
        {"cells": [[3, 0], [3, 1]], "target": 6, "operation": "+"},
        {"cells": [[3, 2], [3, 3]], "target": 4, "operation": "+"},
    ]
    
    solution = [
        [1, 2, 4, 3],
        [3, 1, 2, 4],
        [4, 3, 1, 2],
        [2, 4, 3, 1],
    ]
    
    question = MagicMock(spec=Question)
    question.id = uuid4()
    question.question_type = QuestionType.KENKEN
    question.question_data = {"grid": grid, "cages": cages}
    question.puzzle_solution = {"grid": solution}
    question.correct_answer = str(solution)
    return question


@pytest.fixture
def magic_square_question():
    """Create a valid Magic Square question."""
    grid = [
        [8, 1, 0],
        [0, 5, 0],
        [0, 9, 2],
    ]
    
    solution = [
        [8, 1, 6],
        [3, 5, 7],
        [4, 9, 2],
    ]
    
    question = MagicMock(spec=Question)
    question.id = uuid4()
    question.question_type = QuestionType.MAGIC_SQUARE
    question.question_data = {"grid": grid, "magic_constant": 15}
    question.puzzle_solution = {"grid": solution}
    question.correct_answer = str(solution)
    return question


@pytest.fixture
def logic_grid_question():
    """Create a valid Logic Grid question."""
    question = MagicMock(spec=Question)
    question.id = uuid4()
    question.question_type = QuestionType.LOGIC_GRID
    question.question_data = {
        "categories": ["Person", "Color", "Pet"],
        "items": {
            "Person": ["Alice", "Bob", "Carol"],
            "Color": ["Red", "Blue", "Green"],
            "Pet": ["Cat", "Dog", "Bird"],
        },
        "clues": [
            "Alice doesn't like Red",
            "Bob's pet is Dog",
            "Carol likes Green",
        ],
    }
    question.puzzle_solution = {
        "solution": {
            "Person": ["Alice", "Bob", "Carol"],
            "Color": ["Blue", "Red", "Green"],
            "Pet": ["Cat", "Dog", "Bird"],
        }
    }
    question.correct_answer = str(question.puzzle_solution)
    return question


class TestSudokuValidator:
    """Test Sudoku validation."""

    def test_valid_sudoku_with_solution(self, validator, sudoku_question):
        """Test validation of valid Sudoku with solution."""
        result = validator.validate(sudoku_question)
        
        assert result.is_valid is True
        assert result.details["grid_size"] == 9
        assert result.details["subgrid_size"] == 3
        assert result.details["has_solution"] is True
        assert result.details["solution_valid"] is True

    def test_invalid_sudoku_grid_size(self, validator):
        """Test invalid grid size (not perfect square)."""
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.SUDOKU
        question.question_data = {"grid": [[0]*6 for _ in range(6)]}  # 6x6 invalid
        question.puzzle_solution = {"grid": []}
        
        result = validator.validate(question)
        
        assert result.is_valid is False
        assert any("perfect square" in e for e in result.errors)

    def test_invalid_sudoku_given_violates_rules(self, validator):
        """Test Sudoku with given values that violate rules."""
        grid = [
            [5, 5, 0, 0, 0, 0, 0, 0, 0],  # Duplicate 5 in row
            [0]*9,
            [0]*9,
            [0]*9,
            [0]*9,
            [0]*9,
            [0]*9,
            [0]*9,
            [0]*9,
        ]
        
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.SUDOKU
        question.question_data = {"grid": grid}
        question.puzzle_solution = {"grid": []}
        
        result = validator.validate(question)
        
        assert result.is_valid is False
        assert any("violates Sudoku rules" in e for e in result.errors)

    def test_sudoku_without_solution_solvable(self, validator):
        """Test Sudoku without provided solution but solvable."""
        grid = [
            [5, 3, 0, 0, 7, 0, 0, 0, 0],
            [6, 0, 0, 1, 9, 5, 0, 0, 0],
            [0, 9, 8, 0, 0, 0, 0, 6, 0],
            [8, 0, 0, 0, 6, 0, 0, 0, 3],
            [4, 0, 0, 8, 0, 3, 0, 0, 1],
            [7, 0, 0, 0, 2, 0, 0, 0, 6],
            [0, 6, 0, 0, 0, 0, 2, 8, 0],
            [0, 0, 0, 4, 1, 9, 0, 0, 5],
            [0, 0, 0, 0, 8, 0, 0, 7, 9],
        ]
        
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.SUDOKU
        question.question_data = {"grid": grid}
        question.puzzle_solution = {"grid": []}
        
        result = validator.validate(question)
        
        assert result.details["has_solution"] is False
        assert result.details["solvable"] is True

    def test_few_givens_warning(self, validator):
        """Test warning for too few givens."""
        grid = [[0]*9 for _ in range(9)]  # No givens
        
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.SUDOKU
        question.question_data = {"grid": grid}
        question.puzzle_solution = {"grid": []}
        
        config = MagicMock(spec=PuzzleConfig)
        config.grid_config = {"min_givens": 17}
        
        result = validator.validate(question, config)
        
        assert any("givens" in w for w in result.warnings)


class TestKenKenValidator:
    """Test KenKen validation."""

    def test_valid_kenken(self, validator, kenken_question):
        """Test valid KenKen puzzle."""
        result = validator.validate(kenken_question)
        
        assert result.is_valid is True
        assert result.details["grid_size"] == 4
        assert result.details["cage_count"] == 8

    def test_invalid_kenken_missing_cages(self, validator):
        """Test KenKen with missing cages."""
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.KENKEN
        question.question_data = {"grid": [[0]*4 for _ in range(4)], "cages": []}
        question.puzzle_solution = {"grid": []}
        
        result = validator.validate(question)
        
        assert result.is_valid is False
        assert any("Missing grid or cages" in e for e in result.errors)

    def test_invalid_kenken_cage_operation(self, validator):
        """Test KenKen with invalid operation."""
        cages = [{"cells": [[0, 0]], "target": 1, "operation": "^"}]  # Invalid op
        
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.KENKEN
        question.question_data = {"grid": [[0]*4 for _ in range(4)], "cages": cages}
        question.puzzle_solution = {"grid": []}
        
        result = validator.validate(question)
        
        assert result.is_valid is False
        assert any("invalid operation" in e for e in result.errors)


class TestMagicSquareValidator:
    """Test Magic Square validation."""

    def test_valid_magic_square(self, validator, magic_square_question):
        """Test valid Magic Square."""
        result = validator.validate(magic_square_question)
        
        assert result.is_valid is True
        assert result.details["size"] == 3
        assert result.details["expected_magic_sum"] == 15

    def test_invalid_magic_square_not_square(self, validator):
        """Test non-square grid."""
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.MAGIC_SQUARE
        question.question_data = {"grid": [[1, 2], [3, 4], [5, 6]]}  # 3x2
        question.puzzle_solution = {"grid": []}
        
        result = validator.validate(question)
        
        assert result.is_valid is False
        assert any("not square" in e for e in result.errors)


class TestLogicGridValidator:
    """Test Logic Grid validation."""

    def test_valid_logic_grid(self, validator, logic_grid_question):
        """Test valid Logic Grid."""
        result = validator.validate(logic_grid_question)
        
        assert result.is_valid is True
        assert result.details["category_count"] == 3
        assert result.details["items_per_category"] == 3

    def test_invalid_logic_grid_categories(self, validator):
        """Test Logic Grid with insufficient categories."""
        question = MagicMock(spec=Question)
        question.id = uuid4()
        question.question_type = QuestionType.LOGIC_GRID
        question.question_data = {"categories": ["A"], "items": {"A": [1, 2]}, "clues": []}
        question.puzzle_solution = {}
        
        result = validator.validate(question)
        
        assert result.is_valid is False
        assert any("at least 2 categories" in e for e in result.errors)


class TestNumberMazeValidator:
    """Test Number Maze validation."""

    def test_valid_maze_path(self, validator):
        """Test valid maze path."""
        grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        path = [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2]]
        
        result = validator._validate_maze_path(grid, [0, 0], [2, 2], path, {"type": "arithmetic_sequence"})
        
        assert result is True

    def test_invalid_maze_path_not_adjacent(self, validator):
        """Test invalid path (non-adjacent cells)."""
        grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        path = [[0, 0], [0, 2]]  # Jump from (0,0) to (0,2) - not adjacent
        
        result = validator._validate_maze_path(grid, [0, 0], [2, 2], path, {"type": "arithmetic_sequence"})
        
        assert result is False

    def test_invalid_maze_wrong_start_end(self, validator):
        """Test path with wrong start/end."""
        grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        path = [[0, 1], [0, 2], [1, 2], [2, 2]]  # Wrong start
        
        result = validator._validate_maze_path(grid, [0, 0], [2, 2], path, {"type": "arithmetic_sequence"})
        
        assert result is False


class TestFutoshikiValidator:
    """Test Futoshiki validation."""

    def test_valid_futoshiki_solution(self, validator):
        """Test valid Futoshiki solution."""
        grid = [
            [1, 2, 3, 4],
            [2, 1, 4, 3],
            [3, 4, 1, 2],
            [4, 3, 2, 1],
        ]
        inequalities = [
            [0, 0, ">", 0, 1],  # 1 > 2 is False, but we test the logic
            [1, 0, "<", 1, 1],  # 2 < 1 is False
        ]
        # Fix: make valid inequalities
        inequalities = [
            [0, 0, "<", 0, 1],  # 1 < 2
            [1, 0, ">", 1, 1],  # 2 > 1
        ]
        
        result = validator._validate_futoshiki_solution(grid, inequalities)
        
        assert result is True

    def test_invalid_futoshiki_inequality(self, validator):
        """Test Futoshiki with violated inequality."""
        grid = [
            [1, 2, 3, 4],
            [2, 1, 4, 3],
            [3, 4, 1, 2],
            [4, 3, 2, 1],
        ]
        inequalities = [
            [0, 0, ">", 0, 1],  # 1 > 2 is False
        ]
        
        result = validator._validate_futoshiki_solution(grid, inequalities)
        
        assert result is False


class TestNonogramValidator:
    """Test Nonogram validation."""

    def test_valid_nonogram_solution(self, validator):
        """Test valid Nonogram solution matching clues."""
        grid = [
            [1, 1, 0, 1],
            [0, 1, 1, 1],
            [1, 0, 0, 1],
        ]
        clues = {
            "rows": [[2, 1], [3], [1, 1]],
            "cols": [[1, 1], [2], [1], [3]],
        }
        
        result = validator._validate_nonogram_solution(grid, clues)
        
        assert result is True

    def test_invalid_nonogram_solution(self, validator):
        """Test Nonogram solution not matching clues."""
        grid = [
            [1, 1, 1, 0],  # Row clue [2] but has [3]
            [0, 1, 1, 1],
            [1, 0, 0, 1],
        ]
        clues = {
            "rows": [[2], [3], [1, 1]],
            "cols": [[1, 1], [2], [1], [3]],
        }
        
        result = validator._validate_nonogram_solution(grid, clues)
        
        assert result is False


class TestSlitherlinkValidator:
    """Test Slitherlink validation helper."""

    def test_check_line_clues(self, validator):
        """Test line clue checking."""
        # Line: 1,1,0,1,1 -> runs: [2, 2]
        line = [1, 1, 0, 1, 1]
        clues = [2, 2]
        assert validator._check_line_clues(line, clues) is True
        
        # Line: 1,1,1,0,0 -> runs: [3]
        line = [1, 1, 1, 0, 0]
        clues = [3]
        assert validator._check_line_clues(line, clues) is True
        
        # Mismatch
        line = [1, 1, 0, 1, 1]
        clues = [3]
        assert validator._check_line_clues(line, clues) is False


class TestHitoriValidator:
    """Test Hitori validation."""

    def test_valid_hitori_no_adjacent_shaded(self, validator):
        """Test Hitori with no adjacent shaded cells."""
        grid = [
            [1, 2, 3],
            [2, 3, 1],
            [3, 1, 2],
        ]
        shaded = [
            [True, False, False],
            [False, True, False],
            [False, False, True],
        ]
        
        result = validator._validate_hitori_solution(grid, shaded)
        
        assert result is True

    def test_invalid_hitori_adjacent_shaded(self, validator):
        """Test Hitori with adjacent shaded cells."""
        grid = [
            [1, 2, 3],
            [2, 3, 1],
            [3, 1, 2],
        ]
        shaded = [
            [True, True, False],  # Adjacent shaded
            [False, False, False],
            [False, False, False],
        ]
        
        result = validator._validate_hitori_solution(grid, shaded)
        
        assert result is False

    def test_invalid_hitori_duplicate_unshaded_row(self, validator):
        """Test Hitori with duplicate unshaded in row."""
        grid = [
            [1, 1, 2],
            [2, 3, 1],
            [3, 2, 1],
        ]
        shaded = [
            [False, False, True],
            [False, False, False],
            [False, False, False],
        ]
        
        result = validator._validate_hitori_solution(grid, shaded)
        
        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
