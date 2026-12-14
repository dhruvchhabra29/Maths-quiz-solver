"""Tests for AnswerEvaluator service."""
import pytest
from uuid import uuid4
from unittest.mock import MagicMock

from app.services.answer_evaluator import AnswerEvaluator, EvaluationResult, SubmissionEvaluationResult
from app.services.math_validator import MathValidator
from app.models import Question, AnswerType, Submission, SubmissionAnswer, SubmissionStatus


@pytest.fixture
def math_validator():
    """Create MathValidator instance."""
    return MathValidator()


@pytest.fixture
def answer_evaluator(math_validator):
    """Create AnswerEvaluator instance."""
    return AnswerEvaluator()


@pytest.fixture
def sample_questions():
    """Create sample questions for testing."""
    questions = []
    
    # Integer question
    q1 = MagicMock(spec=Question)
    q1.id = uuid4()
    q1.correct_answer = "42"
    q1.answer_type = AnswerType.INTEGER
    q1.marks = 10
    questions.append(q1)
    
    # Decimal question
    q2 = MagicMock(spec=Question)
    q2.id = uuid4()
    q2.correct_answer = "3.14"
    q2.answer_type = AnswerType.DECIMAL
    q2.marks = 10
    questions.append(q2)
    
    # Fraction question
    q3 = MagicMock(spec=Question)
    q3.id = uuid4()
    q3.correct_answer = "1/2"
    q3.answer_type = AnswerType.FRACTION
    q3.marks = 10
    questions.append(q3)
    
    # Expression question
    q4 = MagicMock(spec=Question)
    q4.id = uuid4()
    q4.correct_answer = "x + y"
    q4.answer_type = AnswerType.EXPRESSION
    q4.marks = 15
    questions.append(q4)
    
    # Choice question
    q5 = MagicMock(spec=Question)
    q5.id = uuid4()
    q5.correct_answer = "B"
    q5.answer_type = AnswerType.CHOICE
    q5.marks = 5
    questions.append(q5)
    
    # Text question
    q6 = MagicMock(spec=Question)
    q6.id = uuid4()
    q6.correct_answer = "The answer is infinity"
    q6.answer_type = AnswerType.TEXT
    q6.marks = 10
    questions.append(q6)
    
    return questions


@pytest.fixture
def sample_submission(sample_questions):
    """Create a sample submission with answers."""
    submission = MagicMock(spec=Submission)
    submission.id = uuid4()
    submission.answers_detail = []
    
    # Correct answers
    for i, q in enumerate(sample_questions):
        ans = MagicMock(spec=SubmissionAnswer)
        ans.question_id = q.id
        ans.answer = q.correct_answer  # All correct
        ans.is_correct = None
        ans.marks_awarded = None
        ans.max_marks = None
        ans.evaluation_details = None
        ans.evaluated_at = None
        submission.answers_detail.append(ans)
    
    return submission


class TestAnswerEvaluator:
    """Test AnswerEvaluator functionality."""

    def test_evaluate_integer_correct(self, answer_evaluator, sample_questions):
        """Test integer answer evaluation - correct."""
        q = sample_questions[0]  # Integer question, answer=42
        result = answer_evaluator.evaluate_answer("42", q, negative_marking=False)
        
        assert result.is_correct is True
        assert result.marks_awarded == 10
        assert result.max_marks == 10
        assert result.evaluation_details["comparison_method"] == "exact"

    def test_evaluate_integer_incorrect(self, answer_evaluator, sample_questions):
        """Test integer answer evaluation - incorrect."""
        q = sample_questions[0]
        result = answer_evaluator.evaluate_answer("43", q, negative_marking=False)
        
        assert result.is_correct is False
        assert result.marks_awarded == 0
        assert result.max_marks == 10

    def test_evaluate_integer_negative_marking(self, answer_evaluator, sample_questions):
        """Test integer with negative marking."""
        q = sample_questions[0]
        result = answer_evaluator.evaluate_answer("43", q, negative_marking=True)
        
        assert result.is_correct is False
        assert result.marks_awarded == -10

    def test_evaluate_decimal_correct(self, answer_evaluator, sample_questions):
        """Test decimal answer evaluation."""
        q = sample_questions[1]  # Decimal, answer=3.14
        result = answer_evaluator.evaluate_answer("3.14", q, negative_marking=False)
        
        assert result.is_correct is True
        assert result.marks_awarded == 10

    def test_evaluate_decimal_tolerance(self, answer_evaluator, sample_questions):
        """Test decimal tolerance."""
        q = sample_questions[1]  # 3.14
        # Within default tolerance (0.01)
        result = answer_evaluator.evaluate_answer("3.141", q, negative_marking=False)
        
        assert result.is_correct is True  # 3.141 - 3.14 = 0.001 <= 0.01

    def test_evaluate_fraction_correct(self, answer_evaluator, sample_questions):
        """Test fraction answer evaluation."""
        q = sample_questions[2]  # Fraction, answer=1/2
        result = answer_evaluator.evaluate_answer("1/2", q, negative_marking=False)
        
        assert result.is_correct is True
        assert result.marks_awarded == 10

    def test_evaluate_fraction_equivalent(self, answer_evaluator, sample_questions):
        """Test equivalent fraction."""
        q = sample_questions[2]  # 1/2
        result = answer_evaluator.evaluate_answer("2/4", q, negative_marking=False)
        
        assert result.is_correct is True  # 2/4 = 1/2

    def test_evaluate_fraction_mixed_number(self, answer_evaluator, sample_questions):
        """Test mixed number fraction."""
        q = MagicMock(spec=Question)
        q.id = uuid4()
        q.correct_answer = "3/2"
        q.answer_type = AnswerType.FRACTION
        q.marks = 10
        
        result = answer_evaluator.evaluate_answer("1 1/2", q, negative_marking=False)
        
        assert result.is_correct is True

    def test_evaluate_expression_correct(self, answer_evaluator, sample_questions):
        """Test algebraic expression evaluation."""
        q = sample_questions[3]  # Expression, answer=x + y
        result = answer_evaluator.evaluate_answer("x + y", q, negative_marking=False)
        
        assert result.is_correct is True
        assert result.marks_awarded == 15

    def test_evaluate_expression_equivalent(self, answer_evaluator, sample_questions):
        """Test equivalent expressions."""
        q = sample_questions[3]  # x + y
        result = answer_evaluator.evaluate_answer("y + x", q, negative_marking=False)
        
        assert result.is_correct is True  # Commutative

    def test_evaluate_expression_different(self, answer_evaluator, sample_questions):
        """Test different expressions."""
        q = sample_questions[3]  # x + y
        result = answer_evaluator.evaluate_answer("x - y", q, negative_marking=False)
        
        assert result.is_correct is False

    def test_evaluate_choice_correct(self, answer_evaluator, sample_questions):
        """Test multiple choice evaluation."""
        q = sample_questions[4]  # Choice, answer=B
        result = answer_evaluator.evaluate_answer("B", q, negative_marking=False)
        
        assert result.is_correct is True
        assert result.marks_awarded == 5

    def test_evaluate_choice_case_insensitive(self, answer_evaluator, sample_questions):
        """Test choice case insensitivity."""
        q = sample_questions[4]  # B
        result = answer_evaluator.evaluate_answer("b", q, negative_marking=False)
        
        assert result.is_correct is True

    def test_evaluate_text_correct(self, answer_evaluator, sample_questions):
        """Test text answer evaluation."""
        q = sample_questions[5]  # Text
        result = answer_evaluator.evaluate_answer("The answer is infinity", q, negative_marking=False)
        
        assert result.is_correct is True
        assert result.marks_awarded == 10

    def test_evaluate_text_case_insensitive(self, answer_evaluator, sample_questions):
        """Test text case insensitivity."""
        q = sample_questions[5]
        result = answer_evaluator.evaluate_answer("the answer is infinity", q, negative_marking=False)
        
        assert result.is_correct is True

    def test_evaluate_unanswered(self, answer_evaluator, sample_questions):
        """Test unanswered question."""
        q = sample_questions[0]
        result = answer_evaluator.evaluate_answer("", q, negative_marking=False)
        
        assert result.is_correct is False
        assert result.marks_awarded == 0
        assert result.evaluation_details["reason"] == "unanswered"

    def test_evaluate_whitespace_only(self, answer_evaluator, sample_questions):
        """Test whitespace-only answer."""
        q = sample_questions[0]
        result = answer_evaluator.evaluate_answer("   ", q, negative_marking=False)
        
        assert result.is_correct is False
        assert result.marks_awarded == 0

    def test_evaluate_submission(self, answer_evaluator, sample_submission, sample_questions):
        """Test full submission evaluation."""
        result = answer_evaluator.evaluate_submission(sample_submission, sample_questions, negative_marking=False)
        
        assert isinstance(result, SubmissionEvaluationResult)
        assert result.submission_id == sample_submission.id
        assert result.total_score == 60  # 10+10+10+15+5+10
        assert result.max_score == 60
        assert result.percentage == 100.0
        assert len(result.answer_results) == 6
        assert all(r.is_correct for r in result.answer_results)

    def test_evaluate_submission_partial(self, answer_evaluator, sample_questions):
        """Test submission with some wrong answers."""
        submission = MagicMock(spec=Submission)
        submission.id = uuid4()
        submission.answers_detail = []
        
        # First 3 correct, last 3 wrong
        for i, q in enumerate(sample_questions):
            ans = MagicMock(spec=SubmissionAnswer)
            ans.question_id = q.id
            ans.answer = q.correct_answer if i < 3 else "wrong"
            ans.is_correct = None
            ans.marks_awarded = None
            ans.max_marks = None
            ans.evaluation_details = None
            ans.evaluated_at = None
            submission.answers_detail.append(ans)
        
        result = answer_evaluator.evaluate_submission(submission, sample_questions, negative_marking=False)

        assert result.total_score == 30  # 10+10+10 (first 3 correct)
        assert result.max_score == 60
        assert result.percentage == pytest.approx(50.0, rel=0.01)  # 30/60 = 50%

    def test_evaluate_submission_negative_marking(self, answer_evaluator, sample_questions):
        """Test submission with negative marking."""
        submission = MagicMock(spec=Submission)
        submission.id = uuid4()
        submission.answers_detail = []
        
        for i, q in enumerate(sample_questions):
            ans = MagicMock(spec=SubmissionAnswer)
            ans.question_id = q.id
            ans.answer = q.correct_answer if i < 3 else "wrong"
            ans.is_correct = None
            ans.marks_awarded = None
            ans.max_marks = None
            ans.evaluation_details = None
            ans.evaluated_at = None
            submission.answers_detail.append(ans)
        
        result = answer_evaluator.evaluate_submission(submission, sample_questions, negative_marking=True)
        
        # 3 correct (30) + 3 wrong (-30) = 0
        assert result.total_score == 0
        assert result.max_score == 60
        assert result.percentage == 0.0

    def test_evaluate_batch(self, answer_evaluator, sample_questions):
        """Test batch evaluation."""
        submissions = []
        for j in range(3):
            sub = MagicMock(spec=Submission)
            sub.id = uuid4()
            sub.answers_detail = []
            for i, q in enumerate(sample_questions):
                ans = MagicMock(spec=SubmissionAnswer)
                ans.question_id = q.id
                ans.answer = q.correct_answer if i < 2 else "wrong"
                ans.is_correct = None
                ans.marks_awarded = None
                ans.max_marks = None
                ans.evaluation_details = None
                ans.evaluated_at = None
                sub.answers_detail.append(ans)
            submissions.append(sub)
        
        results = answer_evaluator.evaluate_batch(submissions, sample_questions, negative_marking=False)
        
        assert len(results) == 3
        assert all(r.total_score == 20 for r in results)  # 2 correct * 10


class TestAnswerEvaluatorEdgeCases:
    """Test edge cases."""

    def test_evaluate_missing_question(self, answer_evaluator, sample_questions):
        """Test evaluation when question not found."""
        submission = MagicMock(spec=Submission)
        submission.id = uuid4()
        submission.answers_detail = []
        
        # Answer for non-existent question
        ans = MagicMock(spec=SubmissionAnswer)
        ans.question_id = uuid4()  # Different ID
        ans.answer = "42"
        ans.is_correct = None
        ans.marks_awarded = None
        ans.max_marks = None
        ans.evaluation_details = None
        ans.evaluated_at = None
        submission.answers_detail.append(ans)
        
        result = answer_evaluator.evaluate_submission(submission, sample_questions, negative_marking=False)
        
        # Should skip missing question
        assert result.total_score == 0
        assert result.max_score == 0
        assert len(result.answer_results) == 0

    def test_evaluate_expression_complex(self, answer_evaluator):
        """Test complex expression evaluation."""
        q = MagicMock(spec=Question)
        q.id = uuid4()
        q.correct_answer = "x**2 + 2*x + 1"
        q.answer_type = AnswerType.EXPRESSION
        q.marks = 10
        
        # Equivalent form
        result = answer_evaluator.evaluate_answer("(x + 1)**2", q, negative_marking=False)
        
        assert result.is_correct is True

    def test_evaluate_decimal_precision(self, answer_evaluator):
        """Test decimal precision edge cases."""
        q = MagicMock(spec=Question)
        q.id = uuid4()
        q.correct_answer = "0.333333"
        q.answer_type = AnswerType.DECIMAL
        q.marks = 10

        # Within tolerance (0.000001 < 0.01)
        result = answer_evaluator.evaluate_answer("0.333334", q, negative_marking=False)
        assert result.is_correct is True

        # Also within tolerance (0.000033 < 0.01)
        result = answer_evaluator.evaluate_answer("0.3333", q, negative_marking=False)
        assert result.is_correct is True

        # Outside tolerance (0.033333 > 0.01)
        result = answer_evaluator.evaluate_answer("0.3", q, negative_marking=False)
        assert result.is_correct is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
