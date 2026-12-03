"""
ThemeMath Backend - Puzzle Generator Service
Generates puzzles of various types using AI and algorithmic approaches.
"""
import json
import logging
import random
from typing import Dict, List, Optional, Any
from uuid import UUID
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import (
    Question, QuestionType, QuestionStatus, Campaign, 
    PuzzleConfig, PuzzleTemplate, PuzzleCategory, PuzzleDifficulty,
    PuzzleGenerationSource, AIProvider
)
from app.services.ai.orchestrator import AIOrchestrator, GenerationRequest
from app.services.puzzle_validator import PuzzleValidator
from app.services.puzzle_config import PuzzleConfigService, DEFAULT_PUZZLE_CONFIGS

logger = logging.getLogger(__name__)


@dataclass
class GeneratedPuzzle:
    """Result of puzzle generation."""
    question_type: QuestionType
    puzzle_category: PuzzleCategory
    puzzle_difficulty: PuzzleDifficulty
    question_text: str
    question_data: Dict
    correct_answer: str
    answer_type: str
    solution_steps: List[str]
    explanation: str
    marks: int
    puzzle_state: Dict
    puzzle_solution: Dict
    theme_adaptation: Optional[Dict] = None
    themed_elements: Optional[Dict] = None
    validation_details: Optional[Dict] = None
    generation_metadata: Optional[Dict] = None


class PuzzleGenerator:
    """Generates puzzles using AI and algorithmic methods."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.config_service = PuzzleConfigService(db)
        self.validator = PuzzleValidator()
        self.ai_orchestrator = AIOrchestrator(db)

    async def generate_puzzles_for_campaign(
        self,
        campaign: Campaign,
        user_id: UUID,
        count: Optional[int] = None,
        specific_types: Optional[List[QuestionType]] = None,
    ) -> List[GeneratedPuzzle]:
        """Generate puzzles for a campaign based on its configuration."""
        count = count or campaign.number_of_questions
        puzzles = []

        # Get puzzle types to generate
        if specific_types:
            puzzle_types = specific_types
        else:
            # Default to a mix of puzzle types based on campaign categories
            puzzle_types = self._select_puzzle_types(campaign, count)

        # Initialize default configs if needed
        await self.config_service.initialize_default_configs()

        for i, ptype in enumerate(puzzle_types[:count]):
            try:
                puzzle = await self.generate_single_puzzle(
                    campaign=campaign,
                    puzzle_type=ptype,
                    question_number=i + 1,
                    user_id=user_id,
                )
                if puzzle:
                    puzzles.append(puzzle)
            except Exception as e:
                logger.error(f"Failed to generate puzzle {i+1} ({ptype}): {e}")
                continue

        return puzzles

    def _select_puzzle_types(self, campaign: Campaign, count: int) -> List[QuestionType]:
        """Select appropriate puzzle types for campaign."""
        # Map mathematics categories to puzzle types
        category_map = {
            "Arithmetic": [QuestionType.KENKEN, QuestionType.KAKURO, QuestionType.CROSSMATH, QuestionType.MAGIC_SQUARE],
            "Algebra": [QuestionType.MATH_RIDDLE, QuestionType.CROSSMATH, QuestionType.LOGIC_GRID],
            "Geometry": [QuestionType.VISUAL_PUZZLE, QuestionType.NONOGRAM, QuestionType.SLITHERLINK],
            "Logic": [QuestionType.SUDOKU, QuestionType.FUTOSHIKI, QuestionType.HITORI, QuestionType.SLITHERLINK, QuestionType.LOGIC_GRID],
            "Number Theory": [QuestionType.MAGIC_SQUARE, QuestionType.NUMBER_MAZE],
            "Probability": [QuestionType.LOGIC_GRID, QuestionType.MATH_RIDDLE],
            "Statistics": [QuestionType.LOGIC_GRID],
            "Fractions": [QuestionType.KENKEN, QuestionType.CROSSMATH],
            "Decimals": [QuestionType.CROSSMATH, QuestionType.MATH_RIDDLE],
            "Percentages": [QuestionType.MATH_RIDDLE, QuestionType.LOGIC_GRID],
        }

        # Collect puzzle types from campaign categories
        puzzle_types = []
        for cat in campaign.mathematics_categories:
            puzzle_types.extend(category_map.get(cat, []))

        # If no specific mapping, use all puzzle types
        if not puzzle_types:
            puzzle_types = [
                QuestionType.SUDOKU, QuestionType.KENKEN, QuestionType.KAKURO,
                QuestionType.LOGIC_GRID, QuestionType.NUMBER_MAZE, QuestionType.CROSSMATH,
                QuestionType.MATH_RIDDLE, QuestionType.VISUAL_PUZZLE, QuestionType.MINI_GAME,
                QuestionType.MAGIC_SQUARE, QuestionType.FUTOSHIKI, QuestionType.HITORI,
                QuestionType.NONOGRAM, QuestionType.SLITHERLINK,
            ]

        # Deduplicate and shuffle
        puzzle_types = list(dict.fromkeys(puzzle_types))
        random.shuffle(puzzle_types)

        # Ensure we have enough types
        while len(puzzle_types) < count:
            puzzle_types.extend(puzzle_types)

        return puzzle_types[:count]

    async def generate_single_puzzle(
        self,
        campaign: Campaign,
        puzzle_type: QuestionType,
        question_number: int,
        user_id: UUID,
    ) -> Optional[GeneratedPuzzle]:
        """Generate a single puzzle of specified type."""
        # Get puzzle config
        puzzle_difficulty = self._map_difficulty(campaign.difficulty_level)
        config = await self.config_service.get_config(puzzle_type, puzzle_difficulty)

        # Try AI generation first
        puzzle = await self._generate_with_ai(campaign, puzzle_type, question_number, config)

        # Fallback to template-based
        if not puzzle:
            puzzle = await self._generate_from_template(campaign, puzzle_type, question_number, config)

        # Fallback to algorithmic generation
        if not puzzle:
            puzzle = await self._generate_algorithmically(campaign, puzzle_type, question_number, config)

        if puzzle:
            # Validate by creating temporary Question object
            temp_question = Question(
                id=UUID(int=0),  # dummy
                campaign_id=UUID(int=0),  # dummy
                question_number=1,
                category=puzzle.puzzle_category.value if isinstance(puzzle.puzzle_category, PuzzleCategory) else str(puzzle.puzzle_category),
                difficulty=campaign.difficulty_level,
                question_type=puzzle.question_type,
                question_text=puzzle.question_text,
                question_data=puzzle.question_data,
                correct_answer=puzzle.correct_answer,
                answer_type=puzzle.answer_type,
                solution_steps=puzzle.solution_steps,
                explanation=puzzle.explanation,
                marks=puzzle.marks,
                puzzle_category=puzzle.puzzle_category if isinstance(puzzle.puzzle_category, PuzzleCategory) else PuzzleCategory.LOGIC,
                puzzle_difficulty=puzzle.puzzle_difficulty,
                generation_source=PuzzleGenerationSource.AI_GENERATED,
                puzzle_state=puzzle.puzzle_state,
                puzzle_solution=puzzle.puzzle_solution,
                theme_adaptation=puzzle.theme_adaptation,
                themed_elements=puzzle.themed_elements,
                generation_metadata=puzzle.generation_metadata,
            )
            validation = self.validator.validate(temp_question)
            puzzle.validation_details = validation.details

            # Apply theme adaptation
            puzzle = self._apply_theme(puzzle, campaign)

        return puzzle

    def _map_difficulty(self, campaign_difficulty: int) -> "PuzzleDifficulty":
        """Map campaign difficulty (1-10) to puzzle difficulty."""
        from app.models import PuzzleDifficulty
        if campaign_difficulty <= 2:
            return PuzzleDifficulty.BEGINNER
        elif campaign_difficulty <= 4:
            return PuzzleDifficulty.EASY
        elif campaign_difficulty <= 6:
            return PuzzleDifficulty.MEDIUM
        elif campaign_difficulty <= 8:
            return PuzzleDifficulty.HARD
        else:
            return PuzzleDifficulty.EXPERT

    async def _generate_with_ai(
        self,
        campaign: Campaign,
        puzzle_type: QuestionType,
        question_number: int,
        config: Optional[PuzzleConfig],
    ) -> Optional[GeneratedPuzzle]:
        """Generate puzzle using AI."""
        try:
            # Build AI prompt
            prompt = self._build_generation_prompt(campaign, puzzle_type, config)

            # Use AI orchestrator
            request = GenerationRequest(
                campaign_title=campaign.title,
                theme=campaign.theme,
                theme_context=campaign.theme_context,
                mathematics_categories=[puzzle_type.value],
                target_grade=campaign.target_grade,
                language=campaign.language,
                number_of_questions=1,
                difficulty_level=campaign.difficulty_level,
                mixed_difficulty=False,
                marks_per_question=campaign.marks_per_question,
                instructions=campaign.instructions,
                question_types=[puzzle_type.value],
                custom_prompt=prompt,
            )

            result = await self.ai_orchestrator.generate_questions(request, user_id=campaign.creator_id, campaign_id=campaign.id)

            if result.questions:
                q = result.questions[0]
                return self._parse_ai_puzzle(q, puzzle_type, campaign)

        except Exception as e:
            logger.warning(f"AI generation failed for {puzzle_type}: {e}")

        return None

    def _build_generation_prompt(
        self,
        campaign: Campaign,
        puzzle_type: QuestionType,
        config: Optional[PuzzleConfig],
    ) -> str:
        """Build prompt for AI puzzle generation."""
        type_names = {
            QuestionType.SUDOKU: "Sudoku",
            QuestionType.KENKEN: "KenKen (arithmetic logic puzzle with cages)",
            QuestionType.KAKURO: "Kakuro (crossword-style sums)",
            QuestionType.LOGIC_GRID: "Logic Grid (deduction puzzle)",
            QuestionType.NUMBER_MAZE: "Number Maze (path-finding with arithmetic rules)",
            QuestionType.CROSSMATH: "CrossMath (crossword-style equations)",
            QuestionType.MATH_RIDDLE: "Math Riddle (story-based word problem)",
            QuestionType.VISUAL_PUZZLE: "Visual Math Puzzle (pattern recognition)",
            QuestionType.MINI_GAME: "Mini-Game (interactive challenge)",
            QuestionType.MAGIC_SQUARE: "Magic Square",
            QuestionType.FUTOSHIKI: "Futoshiki (Latin square with inequalities)",
            QuestionType.HITORI: "Hitori (shade cells to remove duplicates)",
            QuestionType.NONOGRAM: "Nonogram/Picross (reveal picture from clues)",
            QuestionType.SLITHERLINK: "Slitherlink (single loop puzzle)",
        }

        type_desc = type_names.get(puzzle_type, puzzle_type.value)

        prompt = f"""Generate a {type_desc} puzzle for a mathematics competition.

CAMPAIGN CONTEXT:
- Title: {campaign.title}
- Theme: {campaign.theme}
- Theme Context: {campaign.theme_context or "Standard theme-based storytelling"}
- Difficulty Level: {campaign.difficulty_level}/10
- Target Audience: {campaign.target_grade or "University students"}
- Language: {campaign.language}

PUZZLE TYPE: {type_desc}

REQUIREMENTS:
1. Create a complete, solvable puzzle with unique solution
2. Theme the puzzle around "{campaign.theme}" - use characters, story, visuals from this theme
3. Difficulty: {campaign.difficulty_level}/10 (1=beginner, 10=expert)
3. Output MUST be valid JSON with this exact structure:

{{
  "question_number": 1,
  "category": "Logic/Arithmetic/Visual/etc",
  "difficulty": {campaign.difficulty_level},
  "question_type": "{puzzle_type.value}",
  "question": "Human-readable description with theme integration",
  "question_data": {{
    // Puzzle-specific data (grid, clues, cages, etc.)
  }},
  "correct_answer": "Solution representation",
  "answer_type": "expression/json/text",
  "solution_steps": ["Step 1", "Step 2", ...],
  "explanation": "How to solve this puzzle",
  "marks": {campaign.marks_per_question},
  "puzzle_state": {{}},
  "puzzle_solution": {{}},
  "theme_adaptation": {{"theme": "{campaign.theme}", "elements": ["themed elements"]}}
}}

The question_data structure depends on puzzle type:
- Sudoku: {{"grid": [[0,0,3,...],...], "size": 9}}
- KenKen: {{"grid": [...], "cages": [{{"cells": [[r,c],...], "target": 12, "operation": "+"}}, ...], "size": 6}}
- Kakuro: {{"grid": [...], "clues": {{"across": {...}, "down": {...}}}, "width": 9, "height": 9}}
- Logic Grid: {{"categories": [...], "items": {{}}, "clues": [...] }}
- etc.

IMPORTANT: 
- Ensure puzzle is mathematically correct and has unique solution
- Integrate theme deeply (not just surface-level)
- Provide clear solution steps
- Make it engaging and fun!
"""

        return prompt

    def _parse_ai_puzzle(self, ai_question: Dict, puzzle_type: QuestionType, campaign: Campaign) -> GeneratedPuzzle:
        """Parse AI-generated puzzle into GeneratedPuzzle."""
        return GeneratedPuzzle(
            question_type=puzzle_type,
            puzzle_category=ai_question.get("category", "Logic"),
            puzzle_difficulty=self._map_difficulty(campaign.difficulty_level),
            question_text=ai_question.get("question", ""),
            question_data=ai_question.get("question_data", {}),
            correct_answer=str(ai_question.get("correct_answer", "")),
            answer_type=ai_question.get("answer_type", "json"),
            solution_steps=ai_question.get("solution_steps", []),
            explanation=ai_question.get("explanation", ""),
            marks=ai_question.get("marks", campaign.marks_per_question),
            puzzle_state=ai_question.get("puzzle_state", {}),
            puzzle_solution=ai_question.get("puzzle_solution", {}),
            theme_adaptation=ai_question.get("theme_adaptation"),
            themed_elements=ai_question.get("themed_elements"),
            generation_metadata={"provider": "ai", "model": "ai_orchestrator"},
        )

    async def _generate_from_template(
        self,
        campaign: Campaign,
        puzzle_type: QuestionType,
        question_number: int,
        config: Optional[PuzzleConfig],
    ) -> Optional[GeneratedPuzzle]:
        """Generate puzzle from pre-built template."""
        # Find suitable template
        result = await self.db.execute(
            select(PuzzleTemplate).where(
                PuzzleTemplate.puzzle_type == puzzle_type,
                PuzzleTemplate.difficulty_level == self._map_difficulty(campaign.difficulty_level),
                PuzzleTemplate.is_active == True,
            ).order_by(PuzzleTemplate.usage_count.asc())
        )
        template = result.scalars().first()

        if not template:
            return None

        # Adapt template to theme
        adapted = self._adapt_template(template, campaign)

        # Increment usage
        template.usage_count += 1
        await self.db.commit()

        return GeneratedPuzzle(
            question_type=puzzle_type,
            puzzle_category=template.category,
            puzzle_difficulty=template.difficulty_level,
            question_text=adapted["question_text"],
            question_data=adapted["question_data"],
            correct_answer=str(adapted["correct_answer"]),
            answer_type="json",
            solution_steps=adapted.get("solution_steps", []),
            explanation=adapted.get("explanation", ""),
            marks=campaign.marks_per_question,
            puzzle_state=adapted.get("puzzle_state", {}),
            puzzle_solution=adapted.get("puzzle_solution", {}),
            theme_adaptation=adapted.get("theme_adaptation"),
            themed_elements=adapted.get("themed_elements"),
            generation_metadata={"provider": "template", "template_id": str(template.id)},
        )

    def _adapt_template(self, template: "PuzzleTemplate", campaign: Campaign) -> Dict:
        """Adapt template to campaign theme."""
        # Deep copy template data
        import copy
        adapted = copy.deepcopy(template.template_data)

        # Apply theme adaptations
        theme_adaptations = template.theme_adaptations

        # Replace numbers with themed objects if specified
        if "character_replacements" in theme_adaptations:
            replacements = theme_adaptations["character_replacements"]
            # Apply replacements to question data

        # Wrap in story
        if "story_wrapper" in theme_adaptations:
            story = theme_adaptations["story_wrapper"].format(
                theme=campaign.theme,
                campaign_title=campaign.title,
            )

        return {
            "question_text": f"{campaign.theme} Challenge: {template.display_name}",
            "question_data": adapted,
            "correct_answer": template.template_data.get("solution", ""),
            "solution_steps": template.template_data.get("solution_steps", ["Follow the rules", "Apply logic", "Verify solution"]),
            "explanation": f"This {template.display_name} puzzle uses {campaign.theme} theme.",
            "puzzle_state": {},
            "puzzle_solution": template.template_data.get("solution", {}),
            "theme_adaptation": {"theme": campaign.theme, "template": template.name},
            "themed_elements": theme_adaptations,
        }

    async def _generate_algorithmically(
        self,
        campaign: Campaign,
        puzzle_type: QuestionType,
        question_number: int,
        config: Optional[PuzzleConfig],
    ) -> Optional[GeneratedPuzzle]:
        """Generate puzzle algorithmically."""
        generators = {
            QuestionType.SUDOKU: self._generate_sudoku,
            QuestionType.MAGIC_SQUARE: self._generate_magic_square,
            QuestionType.NUMBER_MAZE: self._generate_number_maze,
            QuestionType.MATH_RIDDLE: self._generate_math_riddle,
            QuestionType.MINI_GAME: self._generate_mini_game,
        }

        generator = generators.get(puzzle_type)
        if not generator:
            return None

        return await generator(campaign, config)

    async def _generate_sudoku(self, campaign: Campaign, config: Optional[PuzzleConfig]) -> Optional[GeneratedPuzzle]:
        """Generate Sudoku algorithmically."""
        size = 9
        if config:
            size = config.grid_config.get("grid_size", 9)

        # Generate complete solution first
        solution = self._generate_sudoku_solution(size)

        # Remove cells to create puzzle
        grid = [row[:] for row in solution]
        givens = self._remove_cells_for_difficulty(grid, campaign.difficulty_level)

        return GeneratedPuzzle(
            question_type=QuestionType.SUDOKU,
            puzzle_category="Logic",
            puzzle_difficulty=self._map_difficulty(campaign.difficulty_level),
            question_text=f"Complete this {campaign.theme}-themed Sudoku",
            question_data={"grid": grid, "size": 9, "theme": campaign.theme},
            correct_answer=json.dumps(solution),
            answer_type="json",
            solution_steps=[
                "Start with cells that have only one possible value",
                "Use row, column, and box constraints to eliminate possibilities",
                "Look for naked pairs/triples",
                "Use advanced techniques (X-Wing, Swordfish) if needed",
                "Verify each row, column, and 3x3 box contains 1-9",
            ],
            explanation="Fill the grid so each row, column, and 3x3 box contains digits 1-9 exactly once.",
            marks=10,
            puzzle_state={"grid": givens},
            puzzle_solution={"grid": solution},
            theme_adaptation={"theme": campaign.theme},
            themed_elements={"numbers": f"{campaign.theme} symbols"},
            generation_metadata={"provider": "algorithmic", "algorithm": "backtracking"},
        )

    def _generate_sudoku_solution(self, size: int) -> List[List[int]]:
        """Generate a complete valid Sudoku solution."""
        # Use base pattern for 9x9
        if size == 9:
            base = [
                [1, 2, 3, 4, 5, 6, 7, 8, 9],
                [4, 5, 6, 7, 8, 9, 1, 2, 3],
                [7, 8, 9, 1, 2, 3, 4, 5, 6],
                [2, 3, 4, 5, 6, 7, 8, 9, 1],
                [5, 6, 7, 8, 9, 1, 2, 3, 4],
                [8, 9, 1, 2, 3, 4, 5, 6, 7],
                [3, 4, 5, 6, 7, 8, 9, 1, 2],
                [6, 7, 8, 9, 1, 2, 3, 4, 5],
                [9, 1, 2, 3, 4, 5, 6, 7, 8],
            ]
            # Shuffle rows within bands, columns within stacks, and digits
            import random
            # Shuffle bands
            bands = [base[i:i+3] for i in range(0, 9, 3)]
            random.shuffle(bands)
            base = [row for band in bands for row in band]
            # Shuffle rows within bands
            for i in range(0, 9, 3):
                band = base[i:i+3]
                random.shuffle(band)
                base[i:i+3] = band
            # Transpose, shuffle stacks, transpose back
            base = list(map(list, zip(*base)))
            stacks = [base[i:i+3] for i in range(0, 9, 3)]
            random.shuffle(stacks)
            base = [row for stack in stacks for row in stack]
            base = list(map(list, zip(*base)))
            # Shuffle digits
            digits = list(range(1, 10))
            random.shuffle(digits)
            mapping = {i+1: digits[i] for i in range(9)}
            for r in range(9):
                for c in range(9):
                    base[r][c] = mapping[base[r][c]]
            return base

        # For other sizes, use simple pattern (simplified)
        grid = [[0]*size for _ in range(size)]
        for r in range(size):
            for c in range(size):
                grid[r][c] = (r * (size//3) + r//3 + c) % size + 1
        return grid

    def _remove_cells_for_difficulty(self, grid: List[List[int]], difficulty: int) -> List[List[int]]:
        """Remove cells from solved grid based on difficulty."""
        import random
        givens = [row[:] for row in grid]
        cells = [(r, c) for r in range(9) for c in range(9)]
        random.shuffle(cells)

        # Difficulty maps to cells to remove
        remove_counts = {1: 30, 2: 35, 3: 40, 4: 45, 5: 50, 6: 52, 7: 54, 8: 56, 9: 58, 10: 60}
        to_remove = remove_counts.get(difficulty, 45)

        for r, c in cells[:to_remove]:
            givens[r][c] = 0

        return givens

    async def _generate_magic_square(self, campaign: Campaign, config: Optional[PuzzleConfig]) -> Optional[GeneratedPuzzle]:
        """Generate Magic Square."""
        size = 3
        if config:
            size = config.grid_config.get("default_size", 3)

        # Generate normal magic square using Siamese method
        solution = self._generate_magic_square_solution(size)

        # Create puzzle by removing some cells
        puzzle = [row[:] for row in solution]
        import random
        cells = [(r, c) for r in range(size) for c in range(size)]
        random.shuffle(cells)
        for r, c in cells[:size]:  # Remove ~size cells
            puzzle[r][c] = 0

        magic_constant = size * (size * size + 1) // 2

        return GeneratedPuzzle(
            question_type=QuestionType.MAGIC_SQUARE,
            puzzle_category="Arithmetic",
            puzzle_difficulty=self._map_difficulty(campaign.difficulty_level),
            question_text=f"Complete this {campaign.theme} Magic Square (sum = {magic_constant})",
            question_data={"grid": puzzle, "size": size, "magic_constant": magic_constant, "theme": campaign.theme},
            correct_answer=json.dumps(solution),
            answer_type="json",
            solution_steps=[
                f"Magic constant for {size}x{size} is {magic_constant}",
                "Each row, column, and diagonal must sum to this value",
                "Use the formula: n(n²+1)/2 where n is grid size",
                "Fill in missing numbers using row/col/diagonal sums",
            ],
            explanation=f"Fill the grid so every row, column, and diagonal sums to {magic_constant}.",
            marks=15,
            puzzle_state={"grid": puzzle},
            puzzle_solution={"grid": solution},
            theme_adaptation={"theme": campaign.theme, "magic_constant": magic_constant},
            generation_metadata={"provider": "algorithmic", "algorithm": "siamese_method"},
        )

    def _generate_magic_square_solution(self, size: int) -> List[List[int]]:
        """Generate magic square using Siamese method (odd sizes)."""
        if size % 2 == 1:
            grid = [[0]*size for _ in range(size)]
            r, c = 0, size // 2
            for num in range(1, size*size + 1):
                grid[r][c] = num
                nr, nc = (r - 1) % size, (c + 1) % size
                if grid[nr][nc] != 0:
                    r = (r + 1) % size
                else:
                    r, c = nr, nc
            return grid
        else:
            # For even sizes, use simple pattern
            grid = [[0]*size for _ in range(size)]
            num = 1
            for r in range(size):
                for c in range(size):
                    grid[r][c] = num
                    num += 1
            return grid

    async def _generate_number_maze(self, campaign: Campaign, config: Optional[PuzzleConfig]) -> Optional[GeneratedPuzzle]:
        """Generate Number Maze."""
        size = 8
        if config:
            size = config.grid_config.get("default_size", 8)

        # Generate random grid with arithmetic sequence rule
        grid = [[random.randint(1, 9) for _ in range(size)] for _ in range(size)]

        # Ensure start and end have specific values
        grid[0][0] = 1
        grid[size-1][size-1] = size * size

        # Simple path finding (simplified)
        path = [[0, 0]]
        r, c = 0, 0
        while (r, c) != (size-1, size-1):
            if random.random() < 0.5 and r < size-1:
                r += 1
            elif c < size-1:
                c += 1
            path.append([r, c])

        return GeneratedPuzzle(
            question_type=QuestionType.NUMBER_MAZE,
            puzzle_category="Spatial",
            puzzle_difficulty=self._map_difficulty(campaign.difficulty_level),
            question_text=f"Navigate the {campaign.theme} Number Maze following the arithmetic sequence",
            question_data={"grid": grid, "size": size, "rule": {"type": "arithmetic_sequence", "start": 1}, "start": [0, 0], "end": [size-1, size-1], "theme": campaign.theme},
            correct_answer=json.dumps(path),
            answer_type="json",
            solution_steps=[
                "Start at top-left (value 1)",
                "Move to adjacent cell with next number in sequence",
                "Continue until reaching bottom-right",
                "Path must follow arithmetic progression",
            ],
            explanation="Find a path from start to end where numbers follow the sequence rule.",
            marks=20,
            puzzle_state={"grid": grid, "current_pos": [0, 0], "path": []},
            puzzle_solution={"path": path},
            theme_adaptation={"theme": campaign.theme, "rule": "arithmetic sequence"},
            generation_metadata={"provider": "algorithmic", "algorithm": "procedural"},
        )

    async def _generate_math_riddle(self, campaign: Campaign, config: Optional[PuzzleConfig]) -> Optional[GeneratedPuzzle]:
        """Generate Math Riddle using AI prompt template."""
        # Use a template-based approach for riddles
        riddle_templates = [
            {
                "story": "{character} is on a {theme} adventure. {character} has {a} {items}. {character} gives {b} to a friend. How many does {character} have left?",
                "answer": "{a} - {b}",
                "variables": {"a": "10", "b": "3", "items": "magic crystals", "character": "Explorer"},
            },
            {
                "story": "In the {theme} realm, a {creature} travels {d} distance in {t} time. What is its speed?",
                "answer": "{d} / {t}",
                "variables": {"d": "120", "t": "3", "creature": "dragon"},
            },
        ]

        template = random.choice(riddle_templates)
        vars = template["variables"].copy()
        vars["theme"] = campaign.theme

        story = template["story"].format(**vars)
        answer = eval(template["answer"].format(**vars))

        return GeneratedPuzzle(
            question_type=QuestionType.MATH_RIDDLE,
            puzzle_category="Word",
            puzzle_difficulty=self._map_difficulty(campaign.difficulty_level),
            question_text=story,
            question_data={"variables": vars, "theme": campaign.theme},
            correct_answer=str(answer),
            answer_type="integer",
            solution_steps=[
                f"Identify known values: {vars}",
                f"Apply formula: {template['answer']}",
                f"Calculate: {answer}",
            ],
            explanation=f"Solve the word problem using basic arithmetic.",
            marks=10,
            puzzle_state={},
            puzzle_solution={"answer": answer, "formula": template["answer"]},
            theme_adaptation={"theme": campaign.theme, "template": "riddle"},
            themed_elements={"character": vars.get("character", "Hero")},
            generation_metadata={"provider": "template", "algorithm": "riddle_template"},
        )

    async def _generate_mini_game(self, campaign: Campaign, config: Optional[PuzzleConfig]) -> Optional[GeneratedPuzzle]:
        """Generate Mini Game config."""
        game_types = ["quick_calc", "number_match", "equation_builder"]
        game_type = random.choice(game_types)

        return GeneratedPuzzle(
            question_type=QuestionType.MINI_GAME,
            puzzle_category="Interactive",
            puzzle_difficulty=self._map_difficulty(campaign.difficulty_level),
            question_text=f"Play the {campaign.theme} {game_type.replace('_', ' ').title()} Challenge!",
            question_data={"game_config": {"type": game_type, "levels": 5, "time_limit": 60}, "theme": campaign.theme},
            correct_answer=json.dumps({"completed": True}),
            answer_type="json",
            solution_steps=[f"Complete all {game_type} levels", "Score points for speed and accuracy"],
            explanation="Quick-fire math mini-game. Answer as many as you can!",
            marks=10,
            puzzle_state={"level": 1, "score": 0, "time_remaining": 60},
            puzzle_solution={},
            theme_adaptation={"theme": campaign.theme, "game_type": game_type},
            generation_metadata={"provider": "algorithmic", "algorithm": "mini_game_config"},
        )

    def _apply_theme(self, puzzle: GeneratedPuzzle, campaign: Campaign) -> GeneratedPuzzle:
        """Apply theme adaptations to puzzle."""
        if not puzzle.theme_adaptation:
            puzzle.theme_adaptation = {}

        puzzle.theme_adaptation["theme"] = campaign.theme
        puzzle.theme_adaptation["campaign_title"] = campaign.title

        # Add themed elements if not present
        if not puzzle.themed_elements:
            puzzle.themed_elements = {}

        # Theme-specific element replacements
        theme_elements = {
            "Space Exploration": {"numbers": "star coordinates", "grid": "navigation chart"},
            "Cricket": {"numbers": "runs", "grid": "scoreboard", "path": "pitch"},
            "Harry Potter": {"numbers": "spell power", "grid": "spell matrix"},
            "Shinchan": {"numbers": "chocolate count", "grid": "snack map"},
            "Detective": {"numbers": "clue numbers", "grid": "evidence board"},
        }

        if campaign.theme in theme_elements:
            puzzle.themed_elements.update(theme_elements[campaign.theme])

        return puzzle


# Import needed at top
import random