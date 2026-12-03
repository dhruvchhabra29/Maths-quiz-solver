"""
ThemeMath Backend - Mathematical Validation Service
Validates AI-generated questions using deterministic mathematics.
"""
import re
import logging
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass
from fractions import Fraction
from decimal import Decimal, InvalidOperation

import sympy as sp
from sympy import symbols, simplify, Eq, solve, sympify
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application

from app.schemas import ValidationResult, AnswerType, QuestionData, QuestionType

logger = logging.getLogger(__name__)


@dataclass
class ParsedAnswer:
    """Parsed answer with type information."""
    value: Any
    answer_type: AnswerType
    is_valid: bool
    error: Optional[str] = None


class MathValidator:
    """Validates mathematical questions and answers deterministically."""

    def __init__(self):
        self.transformations = standard_transformations + (implicit_multiplication_application,)
        self._max_expr_length = 500
        self._disallowed_expr_pattern = re.compile(
            r"(__|import|eval|exec|compile|open|getattr|setattr|delattr|globals|locals|lambda|breakpoint|\.[a-zA-Z_])",
            re.IGNORECASE,
        )

    def _safe_parse_expr(self, expression: str):
        """Parse a mathematical expression with input bounds and safety checks."""
        expr_str = expression.strip()
        if not expr_str or len(expr_str) > self._max_expr_length:
            raise ValueError("Expression is empty or exceeds maximum length")
        if self._disallowed_expr_pattern.search(expr_str):
            raise ValueError("Expression contains disallowed tokens")
        # Guard against exponentiation / factorial DoS (e.g. 9**9**9**9)
        if expr_str.count("**") > 2 or expr_str.count("^") > 2:
            raise ValueError("Expression exponent nesting exceeds safe limit")
        if re.search(r"(\*\*|\^)\s*\d{3,}", expr_str):
            raise ValueError("Exponent too large")
        return parse_expr(expr_str, transformations=self.transformations)

    def validate_question(self, question: Dict[str, Any]) -> ValidationResult:
        """Validate a complete question."""
        question_number = question.get("question_number", 0)
        errors = []
        warnings = []

        # Validate required fields
        required_fields = [
            "question_number", "category", "difficulty", "question_type",
            "question", "correct_answer", "answer_type", "solution_steps",
            "explanation", "marks"
        ]
        for field in required_fields:
            if field not in question:
                errors.append(f"Missing required field: {field}")

        if errors:
            return ValidationResult(
                question_number=question_number,
                is_valid=False,
                errors=errors,
            )

        # Validate answer against question
        answer_validation = self._validate_answer(
            question["correct_answer"],
            question["answer_type"],
            question.get("question_data", {}),
            question["question"],
        )

        if not answer_validation.is_valid:
            errors.extend(answer_validation.error or [])

        # Validate solution steps consistency
        steps_validation = self._validate_solution_steps(
            question["solution_steps"],
            question["correct_answer"],
            question["answer_type"],
        )
        if not steps_validation.is_valid:
            warnings.extend(steps_validation.error or [])

        # Check for duplicate/near-duplicate patterns (basic check)
        if self._has_suspicious_patterns(question["question"]):
            warnings.append("Question text has suspicious patterns - review recommended")

        # Validate difficulty consistency
        difficulty_warnings = self._validate_difficulty_consistency(question)
        warnings.extend(difficulty_warnings)

        # Validate question type matches answer type
        type_warnings = self._validate_type_consistency(question)
        warnings.extend(type_warnings)

        return ValidationResult(
            question_id=None,
            question_number=question_number,
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            validated_answer=answer_validation.value if answer_validation.is_valid else None,
            validated_steps=question["solution_steps"] if steps_validation.is_valid else None,
        )

    def _validate_answer(
        self,
        answer: str,
        answer_type: Union[AnswerType, str],
        question_data: Dict[str, Any],
        question_text: str,
    ) -> ParsedAnswer:
        """Validate and parse an answer based on its type."""
        answer_type = AnswerType(answer_type) if isinstance(answer_type, str) else answer_type
        answer = answer.strip()

        try:
            if answer_type == AnswerType.INTEGER:
                value = int(answer)
                return ParsedAnswer(value=value, answer_type=answer_type, is_valid=True)

            elif answer_type == AnswerType.DECIMAL:
                value = Decimal(answer)
                return ParsedAnswer(value=value, answer_type=answer_type, is_valid=True)

            elif answer_type == AnswerType.FRACTION:
                # Parse fraction (e.g., "3/4", "1 1/2")
                value = self._parse_fraction(answer)
                return ParsedAnswer(value=value, answer_type=answer_type, is_valid=True)

            elif answer_type == AnswerType.EXPRESSION:
                # Parse algebraic expression safely
                expr = self._safe_parse_expr(answer)
                return ParsedAnswer(value=expr, answer_type=answer_type, is_valid=True)

            elif answer_type == AnswerType.CHOICE:
                # For multiple choice, validate against choices
                choices = question_data.get("choices", [])
                choice_labels = [c.get("label", "").upper() for c in choices]
                if answer.upper() in choice_labels:
                    return ParsedAnswer(value=answer.upper(), answer_type=answer_type, is_valid=True)
                else:
                    return ParsedAnswer(
                        value=None,
                        answer_type=answer_type,
                        is_valid=False,
                        error=f"Answer '{answer}' not in valid choices: {choice_labels}",
                    )

            elif answer_type == AnswerType.TEXT:
                # For short text answers, just validate it's not empty
                if answer:
                    return ParsedAnswer(value=answer, answer_type=answer_type, is_valid=True)
                else:
                    return ParsedAnswer(
                        value=None,
                        answer_type=answer_type,
                        is_valid=False,
                        error="Text answer cannot be empty",
                    )

            else:
                return ParsedAnswer(
                    value=None,
                    answer_type=answer_type,
                    is_valid=False,
                    error=f"Unknown answer type: {answer_type}",
                )

        except (ValueError, InvalidOperation, SyntaxError) as e:
            return ParsedAnswer(
                value=None,
                answer_type=answer_type,
                is_valid=False,
                error=f"Invalid {answer_type.value} format: {answer} - {str(e)}",
            )

    def _parse_fraction(self, fraction_str: str) -> Fraction:
        """Parse a fraction string into a Fraction object."""
        fraction_str = fraction_str.strip()

        # Handle mixed numbers (e.g., "1 1/2")
        if " " in fraction_str and "/" in fraction_str:
            parts = fraction_str.split(" ")
            whole = int(parts[0])
            frac_part = parts[1]
            num, den = map(int, frac_part.split("/"))
            return Fraction(whole * den + num, den)

        # Handle simple fractions
        if "/" in fraction_str:
            num, den = map(int, fraction_str.split("/"))
            return Fraction(num, den)

        # Handle decimal as fraction
        return Fraction(Decimal(fraction_str))

    def _validate_solution_steps(
        self,
        steps: List[str],
        correct_answer: str,
        answer_type: Union[AnswerType, str],
    ) -> ParsedAnswer:
        """Validate that solution steps are consistent with the answer."""
        if not steps:
            return ParsedAnswer(value=None, answer_type=AnswerType.TEXT, is_valid=True)

        answer_type = AnswerType(answer_type) if isinstance(answer_type, str) else answer_type

        # For numeric answers, try to evaluate the last step
        if answer_type in [AnswerType.INTEGER, AnswerType.DECIMAL, AnswerType.FRACTION]:
            last_step = steps[-1].strip()
            # Look for arithmetic expressions in the last step
            expressions = re.findall(r'[\d\.\s\+\-\*/\(\)]+', last_step)
            for expr_str in expressions:
                expr_str = expr_str.strip()
                if expr_str and any(op in expr_str for op in ['+', '-', '*', '/']):
                    try:
                        # Safely evaluate
                        expr = self._safe_parse_expr(expr_str)
                        result = expr.evalf()
                        expected = self._parse_answer_value(correct_answer, answer_type)
                        if expected is not None:
                            if abs(float(result) - float(expected)) > 0.01:
                                return ParsedAnswer(
                                    value=None,
                                    answer_type=answer_type,
                                    is_valid=False,
                                    error=f"Solution step result {result} doesn't match answer {correct_answer}",
                                )
                    except Exception:
                        pass

        return ParsedAnswer(value=True, answer_type=AnswerType.TEXT, is_valid=True)

    def _parse_answer_value(self, answer: str, answer_type: AnswerType) -> Optional[float]:
        """Parse answer to float for comparison."""
        try:
            if answer_type == AnswerType.INTEGER:
                return float(int(answer))
            elif answer_type == AnswerType.DECIMAL:
                return float(Decimal(answer))
            elif answer_type == AnswerType.FRACTION:
                return float(self._parse_fraction(answer))
        except Exception:
            pass
        return None

    def _validate_difficulty_consistency(self, question: Dict[str, Any]) -> List[str]:
        """Check if question difficulty matches content."""
        warnings = []
        difficulty = question.get("difficulty", 5)
        question_text = question.get("question", "").lower()

        # Check for advanced concepts in low difficulty
        advanced_keywords = ["derivative", "integral", "matrix", "eigenvalue", "polynomial", "logarithm", "trigonometry"]
        if difficulty <= 3:
            for kw in advanced_keywords:
                if kw in question_text:
                    warnings.append(f"Advanced concept '{kw}' found in difficulty {difficulty} question")

        # Check for very simple content in high difficulty
        if difficulty >= 8:
            simple_patterns = [r'\d+\s*\+\s*\d+', r'\d+\s*\-\s*\d+', r'\d+\s*\×\s*\d+', r'\d+\s*\*\s*\d+']
            for pattern in simple_patterns:
                if re.search(pattern, question_text):
                    warnings.append(f"Simple arithmetic pattern found in difficulty {difficulty} question")
                    break

        return warnings

    def _validate_type_consistency(self, question: Dict[str, Any]) -> List[str]:
        """Check if question type matches answer type."""
        warnings = []
        q_type = question.get("question_type")
        a_type = question.get("answer_type")

        compatible = {
            "multiple_choice": ["choice"],
            "numeric": ["integer", "decimal", "fraction"],
            "integer": ["integer"],
            "decimal": ["decimal"],
            "fraction": ["fraction"],
            "algebraic": ["expression"],
            "short_text": ["text"],
            "multi_step": ["integer", "decimal", "fraction", "expression", "text"],
        }

        if q_type in compatible and a_type not in compatible[q_type]:
            warnings.append(f"Question type '{q_type}' may not be compatible with answer type '{a_type}'")

        # For multiple choice, check choices exist
        if q_type == "multiple_choice":
            choices = question.get("question_data", {}).get("choices", [])
            if not choices:
                warnings.append("Multiple choice question has no choices defined")
            else:
                correct_count = sum(1 for c in choices if c.get("is_correct"))
                if correct_count == 0:
                    warnings.append("Multiple choice question has no correct answer marked")
                elif correct_count > 1:
                    warnings.append("Multiple choice question has multiple correct answers marked")

        return warnings

    def _has_suspicious_patterns(self, question_text: str) -> bool:
        """Check for suspicious patterns that might indicate issues."""
        # Check for placeholder text
        placeholders = ["[...]", "TODO", "FIXME", "XXX", "example", "placeholder"]
        text_lower = question_text.lower()
        for ph in placeholders:
            if ph.lower() in text_lower:
                return True

        # Check for incomplete sentences
        if question_text.count("?") == 0 and question_text.count(".") == 0:
            return True

        return False

    def compare_answers(
        self,
        student_answer: str,
        correct_answer: str,
        answer_type: Union[AnswerType, str],
        tolerance: float = 0.01,
    ) -> bool:
        """Compare student answer with correct answer."""
        answer_type = AnswerType(answer_type) if isinstance(answer_type, str) else answer_type

        try:
            student_parsed = self._validate_answer(student_answer, answer_type, {}, "")
            correct_parsed = self._validate_answer(correct_answer, answer_type, {}, "")

            if not student_parsed.is_valid or not correct_parsed.is_valid:
                return False

            if answer_type in [AnswerType.INTEGER, AnswerType.DECIMAL, AnswerType.FRACTION]:
                student_val = float(student_parsed.value)
                correct_val = float(correct_parsed.value)
                return abs(student_val - correct_val) <= tolerance

            elif answer_type == AnswerType.EXPRESSION:
                # Symbolic comparison
                student_expr = student_parsed.value
                correct_expr = correct_parsed.value
                diff = simplify(student_expr - correct_expr)
                return diff == 0

            elif answer_type == AnswerType.CHOICE:
                return student_parsed.value.upper() == correct_parsed.value.upper()

            elif answer_type == AnswerType.TEXT:
                # Case-insensitive comparison for text
                return student_parsed.value.strip().lower() == correct_parsed.value.strip().lower()

        except Exception as e:
            logger.warning(f"Answer comparison failed: {e}")
            return False

        return False

    def evaluate_expression(self, expression: str) -> Optional[float]:
        """Safely evaluate a mathematical expression."""
        try:
            expr = self._safe_parse_expr(expression)
            result = expr.evalf()
            return float(result)
        except Exception:
            return None