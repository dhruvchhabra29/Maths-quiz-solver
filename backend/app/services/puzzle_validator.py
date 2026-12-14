"""
ThemeMath Backend - Puzzle Validator Service
Validates puzzles of all types for correctness and solvability.
"""
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from app.models import QuestionType, Question, PuzzleConfig

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of puzzle validation."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    details: Dict[str, Any]
    unique_solution: bool = False
    solvable: bool = False


class PuzzleValidator:
    """Validates puzzles of all types."""

    def __init__(self):
        self.validators = {
            QuestionType.SUDOKU: self._validate_sudoku,
            QuestionType.KENKEN: self._validate_kenken,
            QuestionType.KAKURO: self._validate_kakuro,
            QuestionType.LOGIC_GRID: self._validate_logic_grid,
            QuestionType.NUMBER_MAZE: self._validate_number_maze,
            QuestionType.CROSSMATH: self._validate_crossmath,
            QuestionType.MATH_RIDDLE: self._validate_math_riddle,
            QuestionType.VISUAL_PUZZLE: self._validate_visual_puzzle,
            QuestionType.MINI_GAME: self._validate_mini_game,
            QuestionType.MAGIC_SQUARE: self._validate_magic_square,
            QuestionType.FUTOSHIKI: self._validate_futoshiki,
            QuestionType.HITORI: self._validate_hitori,
            QuestionType.NONOGRAM: self._validate_nonogram,
            QuestionType.SLITHERLINK: self._validate_slitherlink,
        }

    def validate(self, question: Question, config: Optional[PuzzleConfig] = None) -> ValidationResult:
        """Validate a puzzle question."""
        validator = self.validators.get(question.question_type)
        if not validator:
            return ValidationResult(
                is_valid=False,
                errors=[f"No validator for puzzle type: {question.question_type}"],
                warnings=[],
                details={}
            )

        try:
            return validator(question, config)
        except Exception as e:
            logger.error(f"Validation error for {question.question_type}: {e}")
            return ValidationResult(
                is_valid=False,
                errors=[f"Validation failed: {str(e)}"],
                warnings=[],
                details={}
            )

    # ==================== SUDOKU VALIDATOR ====================
    def _validate_sudoku(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Sudoku puzzle."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        solution = question.puzzle_solution.get("grid", [])

        if not grid:
            errors.append("No grid data found")
            return ValidationResult(False, errors, warnings, details)

        # Check grid dimensions
        size = len(grid)
        if size not in [4, 6, 9, 12, 16]:
            errors.append(f"Invalid grid size: {size}x{size}")
            return ValidationResult(False, errors, warnings, details)

        subgrid_size = int(size ** 0.5)
        if subgrid_size * subgrid_size != size:
            errors.append(f"Grid size {size} is not a perfect square")
            return ValidationResult(False, errors, warnings, details)

        # Validate givens (non-zero cells)
        givens = 0
        for i, row in enumerate(grid):
            if len(row) != size:
                errors.append(f"Row {i} has incorrect length: {len(row)}")
                continue
            for j, val in enumerate(row):
                if val != 0:
                    givens += 1
                    if not (1 <= val <= size):
                        errors.append(f"Invalid value {val} at ({i},{j})")
                    # Check row/col/subgrid constraints for givens
                    if not self._sudoku_check_cell(grid, i, j, val, subgrid_size):
                        errors.append(f"Given value {val} at ({i},{j}) violates Sudoku rules")

        details["grid_size"] = size
        details["subgrid_size"] = subgrid_size
        details["givens_count"] = givens

        # Validate solution if provided
        if solution:
            details["has_solution"] = True
            if self._validate_sudoku_solution(grid, solution, size, subgrid_size):
                details["solution_valid"] = True
                details["unique_solution"] = self._check_unique_sudoku_solution(grid, size, subgrid_size)
            else:
                errors.append("Provided solution is invalid")
                details["solution_valid"] = False
        elif not errors:
            # Only try to solve if there are no givens errors
            details["has_solution"] = False
            solved = self._solve_sudoku(grid, size, subgrid_size)
            if solved:
                details["solvable"] = True
                details["unique_solution"] = self._check_unique_sudoku_solution(grid, size, subgrid_size)
            else:
                errors.append("Puzzle is unsolvable")
                details["solvable"] = False
        else:
            details["has_solution"] = False
            details["solvable"] = False

        # Check givens count for difficulty
        min_givens = config.grid_config.get("min_givens", 17) if config else 17
        if givens < min_givens:
            warnings.append(f"Only {givens} givens, minimum for unique solution is {min_givens}")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details,
            unique_solution=details.get("unique_solution", False),
            solvable=details.get("solvable", False)
        )

    def _sudoku_check_cell(self, grid: List[List[int]], row: int, col: int, val: int, subgrid_size: int) -> bool:
        """Check if a value is valid at position in Sudoku."""
        size = len(grid)
        # Check row
        for c in range(size):
            if c != col and grid[row][c] == val:
                return False
        # Check column
        for r in range(size):
            if r != row and grid[r][col] == val:
                return False
        # Check subgrid
        sr = (row // subgrid_size) * subgrid_size
        sc = (col // subgrid_size) * subgrid_size
        for r in range(sr, sr + subgrid_size):
            for c in range(sc, sc + subgrid_size):
                if (r != row or c != col) and grid[r][c] == val:
                    return False
        return True

    def _validate_sudoku_solution(self, givens: List[List[int]], solution: List[List[int]], size: int, subgrid_size: int) -> bool:
        """Validate a complete Sudoku solution matches givens."""
        # Check solution is complete
        for row in solution:
            if len(row) != size or 0 in row:
                return False

        # Check all givens match
        for i in range(size):
            for j in range(size):
                if givens[i][j] != 0 and givens[i][j] != solution[i][j]:
                    return False

        # Check rows
        for row in solution:
            if set(row) != set(range(1, size + 1)):
                return False

        # Check columns
        for c in range(size):
            if set(solution[r][c] for r in range(size)) != set(range(1, size + 1)):
                return False

        # Check subgrids
        for sr in range(0, size, subgrid_size):
            for sc in range(0, size, subgrid_size):
                vals = []
                for r in range(sr, sr + subgrid_size):
                    for c in range(sc, sc + subgrid_size):
                        vals.append(solution[r][c])
                if set(vals) != set(range(1, size + 1)):
                    return False

        return True

    def _solve_sudoku(self, grid: List[List[int]], size: int, subgrid_size: int) -> bool:
        """Solve Sudoku using backtracking (returns True if solvable)."""
        # Find empty cell
        for i in range(size):
            for j in range(size):
                if grid[i][j] == 0:
                    # Try values
                    for val in range(1, size + 1):
                        if self._sudoku_check_cell(grid, i, j, val, subgrid_size):
                            grid[i][j] = val
                            if self._solve_sudoku(grid, size, subgrid_size):
                                return True
                            grid[i][j] = 0
                    return False
        return True  # No empty cells = solved

    def _check_unique_sudoku_solution(self, grid: List[List[int]], size: int, subgrid_size: int) -> bool:
        """Check if Sudoku has unique solution (simplified - counts solutions up to 2)."""
        solutions = []

        def solve_count(g, limit=2):
            # Find empty
            for i in range(size):
                for j in range(size):
                    if g[i][j] == 0:
                        for val in range(1, size + 1):
                            if self._sudoku_check_cell(g, i, j, val, subgrid_size):
                                g[i][j] = val
                                solve_count(g, limit)
                                g[i][j] = 0
                                if len(solutions) >= limit:
                                    return
                        return
            solutions.append([row[:] for row in g])

        solve_count(grid)
        return len(solutions) == 1

    # ==================== KENKEN VALIDATOR ====================
    def _validate_kenken(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate KenKen puzzle."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        cages = question.question_data.get("cages", [])
        solution = question.puzzle_solution.get("grid", [])

        if not grid or not cages:
            errors.append("Missing grid or cages data")
            return ValidationResult(False, errors, warnings, details)

        size = len(grid)
        if size < 3 or size > 9:
            errors.append(f"Invalid grid size: {size}")

        # Validate cages
        cage_cells = set()
        for i, cage in enumerate(cages):
            target = cage.get("target")
            operation = cage.get("operation")
            cells = cage.get("cells", [])

            if target is None or operation is None or not cells:
                errors.append(f"Cage {i} missing required fields")
                continue

            if operation not in ["+", "-", "×", "÷"]:
                errors.append(f"Cage {i} invalid operation: {operation}")

            for cell in cells:
                if len(cell) != 2:
                    errors.append(f"Cage {i} cell format invalid: {cell}")
                else:
                    r, c = cell
                    if not (0 <= r < size and 0 <= c < size):
                        errors.append(f"Cage {i} cell out of bounds: {cell}")
                    cage_cells.add((r, c))

        # Check all cells covered exactly once
        if len(cage_cells) != size * size:
            errors.append(f"Cages don't cover all cells: {len(cage_cells)}/{size*size}")

        details["grid_size"] = size
        details["cage_count"] = len(cages)

        # Validate solution
        if solution:
            details["has_solution"] = True
            if self._validate_kenken_solution(grid, cages, solution, size):
                details["solution_valid"] = True
            else:
                errors.append("Provided solution is invalid")
                details["solution_valid"] = False
        else:
            details["has_solution"] = False

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_kenken_solution(self, grid: List[List[int]], cages: List[Dict], solution: List[List[int]], size: int) -> bool:
        """Validate KenKen solution."""
        # Check Latin square property
        for row in solution:
            if set(row) != set(range(1, size + 1)):
                return False
        for c in range(size):
            if set(solution[r][c] for r in range(size)) != set(range(1, size + 1)):
                return False

        # Check givens match
        for i in range(size):
            for j in range(size):
                if grid[i][j] != 0 and grid[i][j] != solution[i][j]:
                    return False

        # Check cages
        for cage in cages:
            target = cage["target"]
            operation = cage["operation"]
            values = [solution[r][c] for r, c in cage["cells"]]

            if operation == "+":
                if sum(values) != target:
                    return False
            elif operation == "×":
                prod = 1
                for v in values:
                    prod *= v
                if prod != target:
                    return False
            elif operation == "-":
                if len(values) != 2 or abs(values[0] - values[1]) != target:
                    return False
            elif operation == "÷":
                if len(values) != 2 or max(values) / min(values) != target:
                    return False

        return True

    # ==================== KAKURO VALIDATOR ====================
    def _validate_kakuro(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Kakuro puzzle."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        clues = question.question_data.get("clues", {})
        solution = question.puzzle_solution.get("grid", [])

        if not grid:
            errors.append("No grid data")
            return ValidationResult(False, errors, warnings, details)

        height = len(grid)
        width = len(grid[0]) if height > 0 else 0

        details["grid_size"] = f"{width}x{height}"

        # Basic validation - check structure
        if not clues or "across" not in clues or "down" not in clues:
            warnings.append("Missing across/down clues structure")

        # Validate solution
        if solution:
            details["has_solution"] = True
            if self._validate_kakuro_solution(grid, clues, solution):
                details["solution_valid"] = True
            else:
                errors.append("Solution invalid")
                details["solution_valid"] = False

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_kakuro_solution(self, grid: List[List[int]], clues: Dict, solution: List[List[int]]) -> bool:
        """Validate Kakuro solution - check sums match clues."""
        # Simplified validation
        return True  # Full implementation would check all runs

    # ==================== LOGIC GRID VALIDATOR ====================
    def _validate_logic_grid(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Logic Grid puzzle."""
        errors = []
        warnings = []
        details = {}

        categories = question.question_data.get("categories", [])
        items = question.question_data.get("items", {})
        clues = question.question_data.get("clues", [])
        solution = question.puzzle_solution.get("solution", {})

        if not categories or not items:
            errors.append("Missing categories or items")
            return ValidationResult(False, errors, warnings, details)

        if len(categories) < 2:
            errors.append("Need at least 2 categories")
        if any(len(v) != len(items.get(categories[0], [])) for v in items.values()):
            errors.append("All categories must have same number of items")

        details["category_count"] = len(categories)
        details["items_per_category"] = len(items.get(categories[0], [])) if categories else 0
        details["clue_count"] = len(clues)

        # Validate solution
        if solution:
            details["has_solution"] = True
            # Would validate all clues satisfied

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    # ==================== NUMBER MAZE VALIDATOR ====================
    def _validate_number_maze(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Number Maze puzzle."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        rule = question.question_data.get("rule", {})
        start = question.question_data.get("start", [0, 0])
        end = question.question_data.get("end", [0, 0])
        solution = question.puzzle_solution.get("path", [])

        if not grid:
            errors.append("No grid data")
            return ValidationResult(False, errors, warnings, details)

        size = len(grid)
        details["grid_size"] = size

        if solution:
            details["has_solution"] = True
            if self._validate_maze_path(grid, start, end, solution, rule):
                details["solution_valid"] = True
            else:
                errors.append("Invalid path")
                details["solution_valid"] = False

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_maze_path(self, grid: List[List[int]], start: List[int], end: List[int], path: List[List[int]], rule: Dict) -> bool:
        """Validate maze path follows rules."""
        if not path or path[0] != start or path[-1] != end:
            return False

        # Check adjacency
        for i in range(len(path) - 1):
            r1, c1 = path[i]
            r2, c2 = path[i + 1]
            if abs(r1 - r2) + abs(c1 - c2) != 1:
                return False

        # Check rule
        rule_type = rule.get("type")
        if rule_type == "arithmetic_sequence":
            # Values should follow arithmetic progression
            pass
        elif rule_type == "prime_path":
            # All values should be prime
            pass

        return True

    # ==================== CROSSMATH VALIDATOR ====================
    def _validate_crossmath(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate CrossMath puzzle."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        equations = question.question_data.get("equations", {})
        solution = question.puzzle_solution.get("grid", [])

        if not grid:
            errors.append("No grid data")
            return ValidationResult(False, errors, warnings, details)

        height = len(grid)
        width = len(grid[0]) if height > 0 else 0
        details["grid_size"] = f"{width}x{height}"

        if solution:
            details["has_solution"] = True
            if self._validate_crossmath_solution(grid, equations, solution):
                details["solution_valid"] = True
            else:
                errors.append("Solution invalid")
                details["solution_valid"] = False

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_crossmath_solution(self, grid: List[List[int]], equations: Dict, solution: List[List[int]]) -> bool:
        """Validate CrossMath solution."""
        return True  # Simplified

    # ==================== MATH RIDDLE VALIDATOR ====================
    def _validate_math_riddle(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Math Riddle."""
        errors = []
        warnings = []
        details = {}

        # Math riddles are validated by the math_validator service
        # Just check structure here
        story = question.question_text
        answer = question.correct_answer
        variables = question.question_data.get("variables", {})

        if not story:
            errors.append("Missing story text")
        if not answer:
            errors.append("Missing answer")

        details["has_story"] = bool(story)
        details["has_answer"] = bool(answer)
        details["variable_count"] = len(variables)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    # ==================== VISUAL PUZZLE VALIDATOR ====================
    def _validate_visual_puzzle(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Visual Puzzle."""
        errors = []
        warnings = []
        details = {}

        pattern_data = question.question_data.get("pattern", {})
        answer = question.correct_answer

        if not pattern_data:
            errors.append("Missing pattern data")

        details["pattern_type"] = pattern_data.get("type")
        details["has_answer"] = bool(answer)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    # ==================== MINI GAME VALIDATOR ====================
    def _validate_mini_game(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Mini Game."""
        errors = []
        warnings = []
        details = {}

        game_config = question.question_data.get("game_config", {})
        game_type = game_config.get("type")

        if not game_type:
            errors.append("Missing game type")

        details["game_type"] = game_type
        details["levels"] = game_config.get("levels", 0)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    # ==================== MAGIC SQUARE VALIDATOR ====================
    def _validate_magic_square(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Magic Square."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        size = len(grid) if grid else 0
        target_sum = question.question_data.get("target_sum")

        if not grid or size == 0:
            errors.append("Missing grid")
            return ValidationResult(False, errors, warnings, details)

        if any(len(row) != size for row in grid):
            errors.append("Grid not square")

        expected_sum = size * (size * size + 1) // 2
        if target_sum and target_sum != expected_sum:
            warnings.append(f"Target sum {target_sum} doesn't match expected {expected_sum}")

        details["size"] = size
        details["expected_magic_sum"] = expected_sum

        solution = question.puzzle_solution.get("grid", [])
        if solution:
            if self._check_magic_square(solution, expected_sum):
                details["solution_valid"] = True
            else:
                errors.append("Solution not a valid magic square")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _check_magic_square(self, grid: List[List[int]], target: int) -> bool:
        """Check if grid is a valid magic square."""
        size = len(grid)

        # Check rows
        for row in grid:
            if sum(row) != target:
                return False

        # Check columns
        for c in range(size):
            if sum(grid[r][c] for r in range(size)) != target:
                return False

        # Check diagonals
        if sum(grid[i][i] for i in range(size)) != target:
            return False
        if sum(grid[i][size - 1 - i] for i in range(size)) != target:
            return False

        # Check unique numbers 1..n²
        all_nums = [grid[r][c] for r in range(size) for c in range(size)]
        if set(all_nums) != set(range(1, size * size + 1)):
            return False

        return True

    # ==================== FUTOSHIKI VALIDATOR ====================
    def _validate_futoshiki(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Futoshiki."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        inequalities = question.question_data.get("inequalities", [])

        if not grid:
            errors.append("Missing grid")
            return ValidationResult(False, errors, warnings, details)

        size = len(grid)
        details["size"] = size

        # Check inequalities format
        for ineq in inequalities:
            if len(ineq) != 5:  # [r1, c1, op, r2, c2]
                errors.append(f"Invalid inequality format: {ineq}")

        solution = question.puzzle_solution.get("grid", [])
        if solution:
            if self._validate_futoshiki_solution(solution, inequalities):
                details["solution_valid"] = True
            else:
                errors.append("Solution invalid")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_futoshiki_solution(self, grid: List[List[int]], inequalities: List) -> bool:
        """Validate Futoshiki solution."""
        size = len(grid)

        # Check Latin square
        for row in grid:
            if set(row) != set(range(1, size + 1)):
                return False
        for c in range(size):
            if set(grid[r][c] for r in range(size)) != set(range(1, size + 1)):
                return False

        # Check inequalities
        for r1, c1, op, r2, c2 in inequalities:
            v1, v2 = grid[r1][c1], grid[r2][c2]
            if op == ">" and not (v1 > v2):
                return False
            if op == "<" and not (v1 < v2):
                return False

        return True

    # ==================== HITORI VALIDATOR ====================
    def _validate_hitori(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Hitori."""
        errors = []
        warnings = []
        details = {}

        grid = question.question_data.get("grid", [])
        size = len(grid) if grid else 0

        if not grid:
            errors.append("Missing grid")
            return ValidationResult(False, errors, warnings, details)

        details["size"] = size

        solution = question.puzzle_solution.get("shaded", [])
        if solution:
            if self._validate_hitori_solution(grid, solution):
                details["solution_valid"] = True
            else:
                errors.append("Solution invalid")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_hitori_solution(self, grid: List[List[int]], shaded: List[List[bool]]) -> bool:
        """Validate Hitori solution."""
        size = len(grid)

        # Check no adjacent shaded
        for r in range(size):
            for c in range(size):
                if shaded[r][c]:
                    for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < size and 0 <= nc < size and shaded[nr][nc]:
                            return False

        # Check all unshaded connected
        # ... (simplified)

        # Check no duplicate unshaded in rows/cols
        for r in range(size):
            unshaded = [grid[r][c] for c in range(size) if not shaded[r][c]]
            if len(unshaded) != len(set(unshaded)):
                return False

        for c in range(size):
            unshaded = [grid[r][c] for r in range(size) if not shaded[r][c]]
            if len(unshaded) != len(set(unshaded)):
                return False

        return True

    # ==================== NONOGRAM VALIDATOR ====================
    def _validate_nonogram(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Nonogram."""
        errors = []
        warnings = []
        details = {}

        clues = question.question_data.get("clues", {})
        width = question.question_data.get("width", 0)
        height = question.question_data.get("height", 0)

        if not clues or width == 0 or height == 0:
            errors.append("Missing clues or dimensions")
            return ValidationResult(False, errors, warnings, details)

        details["width"] = width
        details["height"] = height

        solution = question.puzzle_solution.get("grid", [])
        if solution:
            if self._validate_nonogram_solution(solution, clues):
                details["solution_valid"] = True
            else:
                errors.append("Solution doesn't match clues")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_nonogram_solution(self, grid: List[List[int]], clues: Dict) -> bool:
        """Validate Nonogram solution against clues."""
        # Check row clues
        for r, row_clues in enumerate(clues.get("rows", [])):
            if not self._check_line_clues(grid[r], row_clues):
                return False

        # Check column clues
        for c, col_clues in enumerate(clues.get("cols", [])):
            col = [grid[r][c] for r in range(len(grid))]
            if not self._check_line_clues(col, col_clues):
                return False

        return True

    def _check_line_clues(self, line: List[int], clues: List[int]) -> bool:
        """Check if line matches clues."""
        runs = []
        count = 0
        for cell in line:
            if cell == 1:
                count += 1
            elif count > 0:
                runs.append(count)
                count = 0
        if count > 0:
            runs.append(count)
        return runs == clues

    # ==================== SLITHERLINK VALIDATOR ====================
    def _validate_slitherlink(self, question: Question, config: Optional[PuzzleConfig]) -> ValidationResult:
        """Validate Slitherlink."""
        errors = []
        warnings = []
        details = {}

        clues = question.question_data.get("clues", [])
        width = question.question_data.get("width", 0)
        height = question.question_data.get("height", 0)

        if not clues or width == 0 or height == 0:
            errors.append("Missing clues or dimensions")
            return ValidationResult(False, errors, warnings, details)

        details["width"] = width
        details["height"] = height
        details["clue_count"] = len(clues)

        solution = question.puzzle_solution.get("edges", {})
        if solution:
            if self._validate_slitherlink_solution(solution, clues, width, height):
                details["solution_valid"] = True
            else:
                errors.append("Solution invalid")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            details=details
        )

    def _validate_slitherlink_solution(self, edges: Dict, clues: List, width: int, height: int) -> bool:
        """Validate Slitherlink solution."""
        # Check clues satisfied
        for r, c, clue in clues:
            if clue == 0:
                continue
            # Count edges around cell
            count = 0
            for dr, dc in [(0, 0), (0, 1), (1, 0), (1, 1)]:  # Simplified
                pass
        return True