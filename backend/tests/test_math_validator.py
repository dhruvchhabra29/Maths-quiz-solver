"""Tests for MathValidator service."""
import pytest
from unittest.mock import MagicMock

from app.services.math_validator import MathValidator, ParsedAnswer
from app.schemas import ValidationResult, AnswerType, QuestionType


@pytest.fixture
def math_validator():
    """Create MathValidator instance."""
    return MathValidator()


class TestMathValidator:
    """Test MathValidator functionality."""

    def test_validate_integer(self, math_validator):
        """Test integer validation."""
        result = math_validator._validate_answer("42", AnswerType.INTEGER, {}, "")
        
        assert result.is_valid is True
        assert result.value == 42
        assert result.answer_type == AnswerType.INTEGER

    def test_validate_negative_integer(self, math_validator):
        """Test negative integer."""
        result = math_validator._validate_answer("-10", AnswerType.INTEGER, {}, "")
        
        assert result.is_valid is True
        assert result.value == -10

    def test_validate_integer_invalid(self, math_validator):
        """Test invalid integer."""
        result = math_validator._validate_answer("3.14", AnswerType.INTEGER, {}, "")
        
        assert result.is_valid is False
        assert "Invalid" in result.error

    def test_validate_decimal(self, math_validator):
        """Test decimal validation."""
        result = math_validator._validate_answer("3.14159", AnswerType.DECIMAL, {}, "")
        
        assert result.is_valid is True
        assert str(result.value) == "3.14159"

    def test_validate_decimal_invalid(self, math_validator):
        """Test invalid decimal."""
        result = math_validator._validate_answer("abc", AnswerType.DECIMAL, {}, "")
        
        assert result.is_valid is False

    def test_validate_fraction_simple(self, math_validator):
        """Test simple fraction."""
        result = math_validator._validate_answer("3/4", AnswerType.FRACTION, {}, "")
        
        assert result.is_valid is True
        assert result.value == pytest.approx(0.75)

    def test_validate_fraction_mixed(self, math_validator):
        """Test mixed number fraction."""
        result = math_validator._validate_answer("1 1/2", AnswerType.FRACTION, {}, "")
        
        assert result.is_valid is True
        assert result.value == pytest.approx(1.5)

    def test_validate_fraction_from_decimal(self, math_validator):
        """Test decimal parsed as fraction."""
        result = math_validator._validate_answer("0.5", AnswerType.FRACTION, {}, "")
        
        assert result.is_valid is True
        assert result.value == pytest.approx(0.5)

    def test_validate_expression(self, math_validator):
        """Test algebraic expression."""
        result = math_validator._validate_answer("x + y", AnswerType.EXPRESSION, {}, "")
        
        assert result.is_valid is True
        assert hasattr(result.value, 'free_symbols')

    def test_validate_expression_with_multiplication(self, math_validator):
        """Test expression with implicit multiplication."""
        result = math_validator._validate_answer("2x + 3y", AnswerType.EXPRESSION, {}, "")
        
        assert result.is_valid is True

    def test_validate_expression_invalid(self, math_validator):
        """Test invalid expression."""
        result = math_validator._validate_answer("x + + y", AnswerType.EXPRESSION, {}, "")
        
        assert result.is_valid is False

    def test_validate_expression_too_long(self, math_validator):
        """Test expression length limit."""
        long_expr = "x + " * 200  # > 500 chars
        result = math_validator._validate_answer(long_expr, AnswerType.EXPRESSION, {}, "")
        
        assert result.is_valid is False
        assert "too long" in result.error

    def test_validate_expression_deep_nesting(self, math_validator):
        """Test expression nesting limit."""
        deep_expr = "(" * 25 + "x" + ")" * 25  # > 20 depth
        result = math_validator._validate_answer(deep_expr, AnswerType.EXPRESSION, {}, "")
        
        assert result.is_valid is False
        assert "nesting too deep" in result.error

    def test_validate_choice_valid(self, math_validator):
        """Test valid choice answer."""
        question_data = {"choices": [
            {"label": "A", "text": "Option A"},
            {"label": "B", "text": "Option B"},
            {"label": "C", "text": "Option C"},
        ]}
        result = math_validator._validate_answer("B", AnswerType.CHOICE, question_data, "")
        
        assert result.is_valid is True
        assert result.value == "B"

    def test_validate_choice_case_insensitive(self, math_validator):
        """Test choice case insensitivity."""
        question_data = {"choices": [{"label": "A"}, {"label": "B"}]}
        result = math_validator._validate_answer("a", AnswerType.CHOICE, question_data, "")
        
        assert result.is_valid is True
        assert result.value == "A"

    def test_validate_choice_invalid(self, math_validator):
        """Test invalid choice."""
        question_data = {"choices": [{"label": "A"}, {"label": "B"}]}
        result = math_validator._validate_answer("C", AnswerType.CHOICE, question_data, "")
        
        assert result.is_valid is False
        assert "not in valid choices" in result.error

    def test_validate_text(self, math_validator):
        """Test text answer."""
        result = math_validator._validate_answer("Any text answer", AnswerType.TEXT, {}, "")
        
        assert result.is_valid is True
        assert result.value == "Any text answer"

    def test_validate_text_empty(self, math_validator):
        """Test empty text answer."""
        result = math_validator._validate_answer("", AnswerType.TEXT, {}, "")
        
        assert result.is_valid is False
        assert "cannot be empty" in result.error

    def test_parse_fraction_simple(self, math_validator):
        """Test fraction parsing."""
        assert math_validator._parse_fraction("3/4") == pytest.approx(0.75)
        assert math_validator._parse_fraction("1/2") == pytest.approx(0.5)
        assert math_validator._parse_fraction("5/1") == pytest.approx(5)

    def test_parse_fraction_mixed(self, math_validator):
        """Test mixed number parsing."""
        assert math_validator._parse_fraction("1 1/2") == pytest.approx(1.5)
        assert math_validator._parse_fraction("2 3/4") == pytest.approx(2.75)
        assert math_validator._parse_fraction("0 1/2") == pytest.approx(0.5)

    def test_parse_fraction_decimal(self, math_validator):
        """Test decimal as fraction."""
        assert math_validator._parse_fraction("0.5") == pytest.approx(0.5)
        assert math_validator._parse_fraction("1.5") == pytest.approx(1.5)

    def test_compare_answers_integer(self, math_validator):
        """Test integer comparison."""
        assert math_validator.compare_answers("42", "42", AnswerType.INTEGER) is True
        assert math_validator.compare_answers("43", "42", AnswerType.INTEGER) is False

    def test_compare_answers_decimal_tolerance(self, math_validator):
        """Test decimal comparison with tolerance."""
        assert math_validator.compare_answers("3.141", "3.14", AnswerType.DECIMAL) is True
        assert math_validator.compare_answers("3.15", "3.14", AnswerType.DECIMAL) is False  # > 0.01

    def test_compare_answers_fraction(self, math_validator):
        """Test fraction comparison."""
        assert math_validator.compare_answers("1/2", "2/4", AnswerType.FRACTION) is True
        assert math_validator.compare_answers("1/3", "1/2", AnswerType.FRACTION) is False

    def test_compare_answers_expression(self, math_validator):
        """Test expression comparison."""
        assert math_validator.compare_answers("x + y", "y + x", AnswerType.EXPRESSION) is True
        assert math_validator.compare_answers("2*x", "x*2", AnswerType.EXPRESSION) is True
        assert math_validator.compare_answers("x + 1", "x + 2", AnswerType.EXPRESSION) is False

    def test_compare_answers_choice(self, math_validator):
        """Test choice comparison."""
        assert math_validator.compare_answers("A", "A", AnswerType.CHOICE) is True
        assert math_validator.compare_answers("a", "A", AnswerType.CHOICE) is True
        assert math_validator.compare_answers("B", "A", AnswerType.CHOICE) is False

    def test_compare_answers_text(self, math_validator):
        """Test text comparison."""
        assert math_validator.compare_answers("Hello World", "hello world", AnswerType.TEXT) is True
        assert math_validator.compare_answers("Hello", "World", AnswerType.TEXT) is False

    def test_validate_question_valid(self, math_validator):
        """Test validating a complete valid question."""
        question = {
            "question_number": 1,
            "category": "Logic",
            "difficulty": 5,
            "question_type": "sudoku",
            "question": "Complete this Sudoku puzzle",
            "correct_answer": "[[1,2,3],[4,5,6],[7,8,9]]",
            "answer_type": "json",
            "solution_steps": ["Step 1", "Step 2"],
            "explanation": "Fill the grid",
            "marks": 10,
        }
        
        result = math_validator.validate_question(question)
        
        assert result.is_valid is True
        assert result.question_number == 1

    def test_validate_question_missing_fields(self, math_validator):
        """Test validation with missing required fields."""
        question = {
            "question_number": 1,
            "category": "Logic",
            # Missing difficulty, question_type, etc.
        }
        
        result = math_validator.validate_question(question)
        
        assert result.is_valid is False
        assert len(result.errors) > 0
        assert any("Missing required field" in e for e in result.errors)

    def test_validate_question_invalid_answer(self, math_validator):
        """Test validation with invalid answer format."""
        question = {
            "question_number": 1,
            "category": "Logic",
            "difficulty": 5,
            "question_type": "integer",
            "question": "What is 2+2?",
            "correct_answer": "not_a_number",
            "answer_type": "integer",
            "solution_steps": ["Add 2 and 2"],
            "explanation": "Basic addition",
            "marks": 10,
        }
        
        result = math_validator.validate_question(question)
        
        assert result.is_valid is False

    def test_validate_solution_steps_numeric(self, math_validator):
        """Test solution steps validation for numeric answers."""
        steps = [
            "First add 2 + 2",
            "Then multiply by 3",
            "Result: 12",
        ]
        result = math_validator._validate_solution_steps(steps, "12", AnswerType.INTEGER)
        
        assert result.is_valid is True

    def test_validate_solution_steps_mismatch(self, math_validator):
        """Test solution steps with mismatched result."""
        steps = [
            "Add 2 + 2",
            "Result: 5",  # Wrong!
        ]
        result = math_validator._validate_solution_steps(steps, "4", AnswerType.INTEGER)
        
        assert result.is_valid is False
        assert "doesn't match answer" in result.error

    def test_validate_difficulty_consistency_advanced_in_easy(self, math_validator):
        """Test advanced concepts in low difficulty question."""
        question = {
            "difficulty": 2,
            "question": "Find the derivative of x^2",
        }
        
        warnings = math_validator._validate_difficulty_consistency(question)
        
        assert any("derivative" in w for w in warnings)

    def test_validate_difficulty_consistency_simple_in_hard(self, math_validator):
        """Test simple arithmetic in high difficulty question."""
        question = {
            "difficulty": 9,
            "question": "What is 2 + 2?",
        }
        
        warnings = math_validator._validate_difficulty_consistency(question)
        
        assert any("Simple arithmetic" in w for w in warnings)

    def test_validate_type_consistency_mismatch(self, math_validator):
        """Test question type / answer type mismatch."""
        question = {
            "question_type": "multiple_choice",
            "answer_type": "integer",
            "question_data": {},
        }
        
        warnings = math_validator._validate_type_consistency(question)
        
        assert any("not be compatible" in w for w in warnings)

    def test_validate_type_consistency_mc_no_choices(self, math_validator):
        """Test multiple choice without choices."""
        question = {
            "question_type": "multiple_choice",
            "answer_type": "choice",
            "question_data": {"choices": []},
        }
        
        warnings = math_validator._validate_type_consistency(question)
        
        assert any("no choices defined" in w for w in warnings)

    def test_validate_type_consistency_mc_no_correct(self, math_validator):
        """Test multiple choice with no correct answer marked."""
        question = {
            "question_type": "multiple_choice",
            "answer_type": "choice",
            "question_data": {"choices": [
                {"label": "A", "is_correct": False},
                {"label": "B", "is_correct": False},
            ]},
        }
        
        warnings = math_validator._validate_type_consistency(question)
        
        assert any("no correct answer marked" in w for w in warnings)

    def test_has_suspicious_patterns_placeholders(self, math_validator):
        """Test detection of placeholder text."""
        assert math_validator._has_suspicious_patterns("This is a TODO item") is True
        assert math_validator._has_suspicious_patterns("Example question here") is True
        assert math_validator._has_suspicious_patterns("Placeholder text") is True

    def test_has_suspicious_patterns_incomplete(self, math_validator):
        """Test detection of incomplete sentences."""
        assert math_validator._has_suspicious_patterns("This has no punctuation") is True
        assert math_validator._has_suspicious_patterns("This is a complete sentence.") is False

    def test_evaluate_expression(self, math_validator):
        """Test expression evaluation."""
        assert math_validator.evaluate_expression("2 + 3") == 5.0
        assert math_validator.evaluate_expression("10 / 2") == 5.0
        assert math_validator.evaluate_expression("2 * 3 + 4") == 10.0
        assert math_validator.evaluate_expression("(2 + 3) * 4") == 20.0
        assert math_validator.evaluate_expression("invalid") is None

    def test_safe_parse_expr_edge_cases(self, math_validator):
        """Test safe expression parsing edge cases."""
        # Unbalanced parentheses
        with pytest.raises(ValueError, match="Unbalanced parentheses"):
            math_validator._safe_parse_expr("(x + y")
        
        # Valid expression
        expr = math_validator._safe_parse_expr("x**2 + 2*x + 1")
        assert expr is not None


class TestMathValidatorIntegration:
    """Integration tests for MathValidator with schemas."""

    def test_validate_question_schema(self, math_validator):
        """Test validation with schema-like question."""
        question = {
            "question_number": 1,
            "category": "Algebra",
            "difficulty": 5,
            "question_type": "algebraic",
            "question": "Solve for x: 2x + 4 = 10",
            "correct_answer": "3",
            "answer_type": "integer",
            "solution_steps": [
                "Subtract 4 from both sides: 2x = 6",
                "Divide by 2: x = 3",
            ],
            "explanation": "Isolate x by inverse operations",
            "marks": 10,
        }
        
        result = math_validator.validate_question(question)
        
        assert result.is_valid is True
        assert result.validated_answer == 3
        assert result.validated_steps == question["solution_steps"]

    def test_validate_question_fraction_answer(self, math_validator):
        """Test question with fraction answer."""
        question = {
            "question_number": 1,
            "category": "Arithmetic",
            "difficulty": 3,
            "question_type": "fraction",
            "question": "What is 1/2 + 1/4?",
            "correct_answer": "3/4",
            "answer_type": "fraction",
            "solution_steps": [
                "Find common denominator: 4",
                "1/2 = 2/4",
                "2/4 + 1/4 = 3/4",
            ],
            "explanation": "Add fractions with common denominator",
            "marks": 10,
        }
        
        result = math_validator.validate_question(question)
        
        assert result.is_valid is True
        assert result.validated_answer == pytest.approx(0.75)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
