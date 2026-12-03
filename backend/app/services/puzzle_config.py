"""
ThemeMath Backend - Puzzle Configuration Service
Manages puzzle configurations and default setups.
"""
import json
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import PuzzleConfig, PuzzleTemplate, QuestionType, PuzzleCategory, PuzzleDifficulty, PuzzleGenerationSource
from app.core.database import get_db


# Default puzzle configurations for each type
DEFAULT_PUZZLE_CONFIGS = {
    QuestionType.SUDOKU: {
        "display_name": "Sudoku",
        "category": PuzzleCategory.LOGIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Classic 9x9 number placement puzzle",
        "grid_config": {
            "grid_size": 9,
            "subgrid_size": 3,
            "min_givens": 17,
            "max_givens": 35,
            "symmetry_types": ["rotational", "diagonal", "none"]
        },
        "generation_params": {
            "algorithm": "backtracking_with_dancing_links",
            "ensure_unique_solution": True,
            "symmetry": "rotational",
            "difficulty_scoring": {
                "beginner": {"min_givens": 35, "max_givens": 40},
                "easy": {"min_givens": 30, "max_givens": 35},
                "medium": {"min_givens": 26, "max_givens": 30},
                "hard": {"min_givens": 22, "max_givens": 26},
                "expert": {"min_givens": 19, "max_givens": 22},
                "master": {"min_givens": 17, "max_givens": 19}
            }
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_solvability": True,
            "check_sudoku_rules": True,
            "min_clues_for_difficulty": True
        },
        "ui_config": {
            "cell_size": 45,
            "show_candidates": True,
            "allow_pencil_marks": True,
            "highlight_errors": True,
            "show_timer": True,
            "themeable": True,
            "keyboard_navigation": True,
            "touch_friendly": True
        },
        "base_score": 200,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["sudoku puzzle generator", "sudoku puzzles"],
            "allowed_domains": ["sudoku.com", "websudoku.com", "sudokuwiki.org"],
            "min_quality_score": 0.8
        }
    },
    QuestionType.KENKEN: {
        "display_name": "KenKen",
        "category": PuzzleCategory.ARITHMETIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Arithmetic logic puzzle with cages",
        "grid_config": {
            "grid_sizes": [4, 5, 6, 7, 8, 9],
            "default_size": 6,
            "cage_count_range": {"4": [5, 8], "5": [7, 12], "6": [8, 15], "7": [10, 18], "8": [12, 22], "9": [14, 26]},
            "operations": ["+", "-", "×", "÷"],
            "allow_single_cell_cages": True
        },
        "generation_params": {
            "algorithm": "constraint_satisfaction",
            "ensure_unique_solution": True,
            "cage_generation": "random_partition",
            "operation_distribution": {"+": 0.4, "×": 0.3, "-": 0.15, "÷": 0.15}
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_cage_constraints": True,
            "verify_latin_square": True,
            "check_arithmetic_validity": True
        },
        "ui_config": {
            "cell_size": 50,
            "show_cage_borders": True,
            "show_cage_targets": True,
            "highlight_cage_on_select": True,
            "show_candidates": True,
            "allow_pencil_marks": True,
            "themeable": True
        },
        "base_score": 180,
        "time_bonus_enabled": True,
        "hint_penalty": 12,
        "mistake_penalty": 8,
        "web_source_config": {
            "search_terms": ["kenken puzzle", "calcudoku puzzle"],
            "allowed_domains": ["kenkenpuzzle.com", "calcudoku.org"],
            "min_quality_score": 0.75
        }
    },
    QuestionType.KAKURO: {
        "display_name": "Kakuro",
        "category": PuzzleCategory.ARITHMETIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Crossword-style number puzzle with sums",
        "grid_config": {
            "grid_width_range": [7, 15],
            "grid_height_range": [7, 15],
            "default_size": [9, 9],
            "black_cell_ratio": 0.15,
            "sum_range": [3, 45],
            "run_length_range": [2, 9]
        },
        "generation_params": {
            "algorithm": "exact_cover",
            "ensure_unique_solution": True,
            "clue_placement": "crossword_style",
            "sum_distribution": "balanced"
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_sum_constraints": True,
            "verify_no_duplicates_in_run": True,
            "check_clue_consistency": True
        },
        "ui_config": {
            "cell_size": 40,
            "show_clues": True,
            "highlight_run_on_select": True,
            "show_possible_combinations": True,
            "allow_pencil_marks": True,
            "themeable": True
        },
        "base_score": 190,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["kakuro puzzle", "cross sums puzzle"],
            "allowed_domains": ["kakuro.com", "kakurolive.com"],
            "min_quality_score": 0.75
        }
    },
    QuestionType.LOGIC_GRID: {
        "display_name": "Logic Grid Puzzle",
        "category": PuzzleCategory.LOGIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Deduction puzzle with categories and clues",
        "grid_config": {
            "category_count_range": [3, 5],
            "items_per_category_range": [3, 6],
            "clue_count_range": [8, 20],
            "clue_types": ["direct", "negative", "relative", "conditional", "exclusive"]
        },
        "generation_params": {
            "algorithm": "propositional_logic",
            "ensure_unique_solution": True,
            "clue_generation": "minimal_sufficient_set",
            "difficulty_scaling": {
                "beginner": {"categories": 3, "items": 3, "clues": 6},
                "easy": {"categories": 3, "items": 4, "clues": 10},
                "medium": {"categories": 4, "items": 4, "clues": 14},
                "hard": {"categories": 4, "items": 5, "clues": 18},
                "expert": {"categories": 5, "items": 5, "clues": 22},
                "master": {"categories": 5, "items": 6, "clues": 26}
            }
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_clue_consistency": True,
            "check_logical_necessity": True,
            "verify_no_contradictions": True
        },
        "ui_config": {
            "grid_cell_size": 30,
            "show_category_labels": True,
            "allow_cross_out": True,
            "allow_check_mark": True,
            "clue_panel_width": 300,
            "auto_cross_out": True,
            "themeable": True
        },
        "base_score": 170,
        "time_bonus_enabled": True,
        "hint_penalty": 20,
        "mistake_penalty": 15,
        "web_source_config": {
            "search_terms": ["logic grid puzzle", "logic puzzle grid"],
            "allowed_domains": ["logic-puzzles.org", "brainzilla.com"],
            "min_quality_score": 0.8
        }
    },
    QuestionType.NUMBER_MAZE: {
        "display_name": "Number Maze",
        "category": PuzzleCategory.SPATIAL,
        "difficulty_level": PuzzleDifficulty.EASY,
        "description": "Navigate through a grid following number rules",
        "grid_config": {
            "grid_size_range": [5, 12],
            "default_size": 8,
            "rule_types": ["arithmetic_sequence", "prime_path", "factor_path", "multiple_path", "sum_path"],
            "start_end_corners": True
        },
        "generation_params": {
            "algorithm": "graph_search",
            "ensure_unique_path": True,
            "path_length_factor": 1.5,
            "distractor_density": 0.3
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_path_validity": True,
            "check_reachability": True
        },
        "ui_config": {
            "cell_size": 45,
            "show_path_drawing": True,
            "allow_undo": True,
            "highlight_valid_moves": True,
            "themeable": True,
            "touch_friendly": True
        },
        "base_score": 120,
        "time_bonus_enabled": True,
        "hint_penalty": 10,
        "mistake_penalty": 5,
        "web_source_config": {
            "search_terms": ["number maze puzzle", "math maze puzzle"],
            "allowed_domains": [],
            "min_quality_score": 0.7
        }
    },
    QuestionType.CROSSMATH: {
        "display_name": "CrossMath",
        "category": PuzzleCategory.ARITHMETIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Crossword-style math equations",
        "grid_config": {
            "grid_width_range": [5, 9],
            "grid_height_range": [5, 9],
            "default_size": [7, 7],
            "equation_types": ["horizontal", "vertical"],
            "operations": ["+", "-", "×", "÷"],
            "result_range": [0, 100]
        },
        "generation_params": {
            "algorithm": "constraint_satisfaction",
            "ensure_unique_solution": True,
            "equation_balance": "mixed",
            "difficulty_scaling": {
                "beginner": {"grid": [5, 5], "ops": ["+", "-"], "max_result": 20},
                "easy": {"grid": [6, 6], "ops": ["+", "-", "×"], "max_result": 50},
                "medium": {"grid": [7, 7], "ops": ["+", "-", "×", "÷"], "max_result": 100},
                "hard": {"grid": [8, 8], "ops": ["+", "-", "×", "÷"], "max_result": 200},
                "expert": {"grid": [9, 9], "ops": ["+", "-", "×", "÷"], "max_result": 500}
            }
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_equations": True,
            "verify_no_division_by_zero": True,
            "check_integer_results": True
        },
        "ui_config": {
            "cell_size": 45,
            "show_equation_highlight": True,
            "allow_pencil_marks": True,
            "highlight_conflicts": True,
            "themeable": True
        },
        "base_score": 160,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["crossmath puzzle", "math crossword puzzle"],
            "allowed_domains": [],
            "min_quality_score": 0.7
        }
    },
    QuestionType.MATH_RIDDLE: {
        "display_name": "Math Riddle",
        "category": PuzzleCategory.WORD,
        "difficulty_level": PuzzleDifficulty.EASY,
        "description": "Story-based math word problems with a twist",
        "grid_config": {
            "story_length_range": [50, 300],
            "variables_count_range": [1, 5],
            "equation_complexity": ["linear", "quadratic", "system"],
            "riddle_types": ["age", "distance", "work", "mixture", "geometry", "probability"]
        },
        "generation_params": {
            "algorithm": "template_based_ai",
            "ensure_solvable": True,
            "theme_integration": "deep",
            "story_quality": "engaging"
        },
        "validation_rules": {
            "check_mathematical_correctness": True,
            "verify_solution_exists": True,
            "check_theme_consistency": True,
            "verify_answer_type": True
        },
        "ui_config": {
            "text_size": 16,
            "show_story": True,
            "allow_scratchpad": True,
            "show_hints": True,
            "themeable": True
        },
        "base_score": 100,
        "time_bonus_enabled": False,
        "hint_penalty": 20,
        "mistake_penalty": 0,
        "web_source_config": {
            "search_terms": ["math riddle", "math word problem"],
            "allowed_domains": ["brilliant.org", "mathisfun.com"],
            "min_quality_score": 0.8
        }
    },
    QuestionType.VISUAL_PUZZLE: {
        "display_name": "Visual Math Puzzle",
        "category": PuzzleCategory.VISUAL,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Pattern recognition and visual reasoning with numbers",
        "grid_config": {
            "pattern_types": ["sequence", "matrix", "geometric", "fractal", "symmetry"],
            "grid_sizes": [[3, 3], [4, 4], [5, 5], [6, 6]],
            "pattern_complexity": ["simple", "moderate", "complex"]
        },
        "generation_params": {
            "algorithm": "pattern_generation",
            "ensure_unique_answer": True,
            "visual_clarity": "high",
            "theme_adaptation": "color_and_shape"
        },
        "validation_rules": {
            "check_pattern_consistency": True,
            "verify_unique_solution": True,
            "check_visual_ambiguity": False
        },
        "ui_config": {
            "image_size": 300,
            "allow_zoom": True,
            "show_grid_overlay": True,
            "allow_annotation": True,
            "themeable": True
        },
        "base_score": 150,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["visual math puzzle", "pattern recognition puzzle"],
            "allowed_domains": [],
            "min_quality_score": 0.7
        }
    },
    QuestionType.MINI_GAME: {
        "display_name": "Math Mini-Game",
        "category": PuzzleCategory.INTERACTIVE,
        "difficulty_level": PuzzleDifficulty.EASY,
        "description": "Interactive quick-play math challenges",
        "grid_config": {
            "game_types": ["quick_calc", "number_match", "equation_builder", "fraction_frenzy", "geometry_dash"],
            "time_limits": [30, 60, 90, 120],
            "levels_per_game": [5, 10, 15],
            "scoring": "time_based"
        },
        "generation_params": {
            "algorithm": "procedural_generation",
            "ensure_progression": True,
            "adaptive_difficulty": True,
            "replayability": "high"
        },
        "validation_rules": {
            "check_game_balance": True,
            "verify_scoring_fairness": True,
            "check_accessibility": True
        },
        "ui_config": {
            "fullscreen": True,
            "touch_controls": True,
            "sound_effects": True,
            "particle_effects": True,
            "leaderboard": True,
            "themeable": True,
            "mobile_optimized": True
        },
        "base_score": 80,
        "time_bonus_enabled": True,
        "hint_penalty": 5,
        "mistake_penalty": 3,
        "web_source_config": {
            "search_terms": ["math mini game", "educational math game"],
            "allowed_domains": [],
            "min_quality_score": 0.6
        }
    },
    QuestionType.MAGIC_SQUARE: {
        "display_name": "Magic Square",
        "category": PuzzleCategory.ARITHMETIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Fill grid so rows, columns, diagonals sum to same number",
        "grid_config": {
            "sizes": [3, 4, 5, 6],
            "default_size": 3,
            "magic_constant_formula": "n(n²+1)/2",
            "variations": ["normal", "prime", "negative_allowed", "decimal"]
        },
        "generation_params": {
            "algorithm": "siamese_method_extended",
            "ensure_unique_solution": False,  # Multiple solutions possible
            "variation": "normal"
        },
        "validation_rules": {
            "verify_magic_constant": True,
            "check_rows_cols_diags": True,
            "check_unique_numbers": True
        },
        "ui_config": {
            "cell_size": 55,
            "show_magic_constant": True,
            "highlight_completed_lines": True,
            "show_running_sums": True,
            "allow_pencil_marks": True,
            "themeable": True
        },
        "base_score": 140,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["magic square puzzle"],
            "allowed_domains": ["mathworld.wolfram.com"],
            "min_quality_score": 0.8
        }
    },
    QuestionType.FUTOSHIKI: {
        "display_name": "Futoshiki",
        "category": PuzzleCategory.LOGIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Latin square with inequality constraints",
        "grid_config": {
            "sizes": [4, 5, 6, 7, 8],
            "default_size": 5,
            "inequality_density": 0.3,
            "inequality_types": [">", "<"]
        },
        "generation_params": {
            "algorithm": "constraint_satisfaction",
            "ensure_unique_solution": True,
            "inequality_placement": "strategic"
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_latin_square": True,
            "verify_inequalities": True
        },
        "ui_config": {
            "cell_size": 45,
            "show_inequalities": True,
            "highlight_violations": True,
            "allow_pencil_marks": True,
            "themeable": True
        },
        "base_score": 160,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["futoshiki puzzle", "inequality puzzle"],
            "allowed_domains": ["futoshiki.com"],
            "min_quality_score": 0.75
        }
    },
    QuestionType.HITORI: {
        "display_name": "Hitori",
        "category": PuzzleCategory.LOGIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Shade cells so no duplicate numbers in rows/columns",
        "grid_config": {
            "sizes": [5, 6, 7, 8, 9, 10],
            "default_size": 7,
            "number_range": [1, 9],
            "shaded_ratio": 0.3
        },
        "generation_params": {
            "algorithm": "exact_cover",
            "ensure_unique_solution": True,
            "shaded_cell_distribution": "balanced"
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_no_adjacent_shaded": True,
            "verify_all_unshaded_connected": True,
            "verify_no_duplicates_visible": True
        },
        "ui_config": {
            "cell_size": 40,
            "shade_on_click": True,
            "mark_circle_on_right_click": True,
            "highlight_violations": True,
            "themeable": True
        },
        "base_score": 150,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["hitori puzzle"],
            "allowed_domains": ["nikoli.co.jp"],
            "min_quality_score": 0.8
        }
    },
    QuestionType.NONOGRAM: {
        "display_name": "Nonogram (Picross)",
        "category": PuzzleCategory.VISUAL,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Reveal picture by filling cells based on number clues",
        "grid_config": {
            "sizes": [[5, 5], [10, 10], [15, 15], [20, 20], [25, 25]],
            "default_size": [15, 15],
            "clue_generation": "from_image",
            "color_support": True
        },
        "generation_params": {
            "algorithm": "image_to_clues",
            "ensure_unique_solution": True,
            "image_complexity": "moderate"
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_clues_match": True
        },
        "ui_config": {
            "cell_size": 25,
            "show_clues": True,
            "cross_out_on_right_click": True,
            "auto_fill_trivial": True,
            "highlight_errors": True,
            "themeable": True,
            "zoomable": True
        },
        "base_score": 200,
        "time_bonus_enabled": True,
        "hint_penalty": 10,
        "mistake_penalty": 5,
        "web_source_config": {
            "search_terms": ["nonogram puzzle", "picross puzzle", "griddlers puzzle"],
            "allowed_domains": ["nonograms.org", "picross.com"],
            "min_quality_score": 0.8
        }
    },
    QuestionType.SLITHERLINK: {
        "display_name": "Slitherlink",
        "category": PuzzleCategory.LOGIC,
        "difficulty_level": PuzzleDifficulty.MEDIUM,
        "description": "Draw single loop connecting dots based on number clues",
        "grid_config": {
            "sizes": [5, 6, 7, 8, 9, 10],
            "default_size": 7,
            "clue_density": 0.25,
            "clue_values": [0, 1, 2, 3]
        },
        "generation_params": {
            "algorithm": "loop_generation",
            "ensure_unique_solution": True,
            "loop_complexity": "moderate"
        },
        "validation_rules": {
            "check_unique_solution": True,
            "verify_single_loop": True,
            "verify_clue_satisfaction": True,
            "check_no_dead_ends": True
        },
        "ui_config": {
            "dot_size": 8,
            "line_width": 3,
            "draw_on_drag": True,
            "mark_x_on_right_click": True,
            "highlight_violations": True,
            "themeable": True
        },
        "base_score": 170,
        "time_bonus_enabled": True,
        "hint_penalty": 15,
        "mistake_penalty": 10,
        "web_source_config": {
            "search_terms": ["slitherlink puzzle", "fences puzzle", "loop puzzle"],
            "allowed_domains": ["nikoli.co.jp", "puzzle-loop.com"],
            "min_quality_score": 0.8
        }
    },
}


class PuzzleConfigService:
    """Service for managing puzzle configurations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def initialize_default_configs(self) -> List[PuzzleConfig]:
        """Create default puzzle configurations if they don't exist."""
        configs = []
        for puzzle_type, config_data in DEFAULT_PUZZLE_CONFIGS.items():
            # Check if config exists
            existing = await self.db.execute(
                select(PuzzleConfig).where(
                    PuzzleConfig.puzzle_type == puzzle_type,
                    PuzzleConfig.difficulty_level == config_data["difficulty_level"]
                )
            )
            if existing.scalar_one_or_none():
                continue

            config = PuzzleConfig(
                puzzle_type=puzzle_type,
                category=config_data["category"],
                difficulty_level=config_data["difficulty_level"],
                display_name=config_data["display_name"],
                description=config_data["description"],
                grid_config=config_data["grid_config"],
                generation_params=config_data["generation_params"],
                validation_rules=config_data["validation_rules"],
                ui_config=config_data["ui_config"],
                base_score=config_data["base_score"],
                time_bonus_enabled=config_data["time_bonus_enabled"],
                hint_penalty=config_data["hint_penalty"],
                mistake_penalty=config_data["mistake_penalty"],
                web_source_config=config_data.get("web_source_config"),
                is_system=True,
                is_active=True,
            )
            self.db.add(config)
            configs.append(config)

        if configs:
            await self.db.commit()
            for c in configs:
                await self.db.refresh(c)

        return configs

    async def get_config(self, puzzle_type: QuestionType, difficulty: PuzzleDifficulty) -> Optional[PuzzleConfig]:
        """Get puzzle configuration for type and difficulty."""
        result = await self.db.execute(
            select(PuzzleConfig).where(
                PuzzleConfig.puzzle_type == puzzle_type,
                PuzzleConfig.difficulty_level == difficulty,
                PuzzleConfig.is_active == True
            )
        )
        return result.scalar_one_or_none()

    async def get_all_configs(self, puzzle_type: Optional[QuestionType] = None) -> List[PuzzleConfig]:
        """Get all active puzzle configurations."""
        query = select(PuzzleConfig).where(PuzzleConfig.is_active == True)
        if puzzle_type:
            query = query.where(PuzzleConfig.puzzle_type == puzzle_type)
        result = await self.db.execute(query.order_by(PuzzleConfig.puzzle_type, PuzzleConfig.difficulty_level))
        return list(result.scalars().all())

    async def create_config(self, config: PuzzleConfig) -> PuzzleConfig:
        """Create a new puzzle configuration."""
        self.db.add(config)
        await self.db.commit()
        await self.db.refresh(config)
        return config