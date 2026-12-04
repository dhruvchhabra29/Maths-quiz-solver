"""
ThemeMath Backend - Answer Evaluation Service
Evaluates student submissions against correct answers.
"""
import logging
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from uuid import UUID

from app.services.math_validator import MathValidator
from app.models import Question, AnswerType, Submission, SubmissionAnswer, SubmissionStatus

logger = logging.getLogger(__name__)


@dataclass
class EvaluationResult:
    """Result of evaluating a single answer."""
    question_id: UUID
    is_correct: bool
    marks_awarded: int
    max_marks: int
    evaluation_details: Dict[str, Any]


@dataclass
class SubmissionEvaluationResult:
    """Result of evaluating a complete submission."""
    submission_id: UUID
    total_score: int
    max_score: int
    percentage: float
    answer_results: List[EvaluationResult]


class AnswerEvaluator:
    """Evaluates student answers against correct answers."""

    def __init__(self):
        self.math_validator = MathValidator()

    def evaluate_submission(
        self,
        submission: Submission,
        questions: List[Question],
        negative_marking: bool = False,
    ) -> SubmissionEvaluationResult:
        """Evaluate a complete submission."""
        answer_results = []
        total_score = 0
        max_score = 0

        # Build a lookup of submitted answers by question id.
        answer_map = {answer.question_id: answer for answer in submission.answers_detail}

        # Evaluate every approved question (including unanswered ones) so the
        # score denominator is the full campaign total. Iterating only over
        # submitted answers would let a student submit one trivial answer and
        # still be scored as 100%.
        for question in questions:
            answer = answer_map.get(question.id)
            result = self.evaluate_answer(
                student_answer=answer.answer if answer else "",
                question=question,
                negative_marking=negative_marking,
            )

            if answer is not None:
                answer.is_correct = result.is_correct
                answer.marks_awarded = result.marks_awarded
                answer.max_marks = result.max_marks
                answer.evaluation_details = result.evaluation_details
                answer.evaluated_at = func.now()

            answer_results.append(result)
            total_score += result.marks_awarded
            max_score += result.max_marks

        percentage = (total_score / max_score * 100) if max_score > 0 else 0.0

        return SubmissionEvaluationResult(
            submission_id=submission.id,
            total_score=total_score,
            max_score=max_score,
            percentage=round(percentage, 2),
            answer_results=answer_results,
        )

    def evaluate_answer(
        self,
        student_answer: str,
        question: Question,
        negative_marking: bool = False,
    ) -> EvaluationResult:
        """Evaluate a single answer."""
        max_marks = question.marks

        # Handle unanswered questions
        if not student_answer or not student_answer.strip():
            return EvaluationResult(
                question_id=question.id,
                is_correct=False,
                marks_awarded=0,
                max_marks=max_marks,
                evaluation_details={"reason": "unanswered"},
            )

        # Compare answers using math validator
        is_correct = self.math_validator.compare_answers(
            student_answer=student_answer.strip(),
            correct_answer=question.correct_answer,
            answer_type=question.answer_type,
        )

        if is_correct:
            marks_awarded = max_marks
        else:
            marks_awarded = -max_marks if negative_marking else 0

        evaluation_details = {
            "student_answer": student_answer,
            "correct_answer": question.correct_answer,
            "answer_type": question.answer_type.value,
            "comparison_method": "exact" if question.answer_type in [AnswerType.INTEGER, AnswerType.CHOICE] else "tolerance",
        }

        return EvaluationResult(
            question_id=question.id,
            is_correct=is_correct,
            marks_awarded=marks_awarded,
            max_marks=max_marks,
            evaluation_details=evaluation_details,
        )

    def evaluate_batch(
        self,
        submissions: List[Submission],
        questions: List[Question],
        negative_marking: bool = False,
    ) -> List[SubmissionEvaluationResult]:
        """Evaluate multiple submissions."""
        results = []
        for submission in submissions:
            result = self.evaluate_submission(submission, questions, negative_marking)
            results.append(result)
        return results


# Import func for timestamps
from sqlalchemy import func