"""
ThemeMath Backend - Response Sanitizers

Helpers that strip answer-revealing fields from puzzle payloads before they
are returned to students. Puzzle data is intentionally flexible (arbitrary
JSON), so a key allow-list is not practical; instead we remove any key whose
normalized name matches a known answer-leaking field. This also catches nested
structures such as multiple-choice options that embed ``is_correct``.
"""
from typing import Any


# Keys whose values must never be exposed to a student. Keys are normalized by
# lower-casing and removing non-alphanumeric characters, so ``is_correct``,
# ``Is-Correct`` and ``isCorrect`` all normalize to ``iscorrect``.
_ANSWER_KEY_NAMES = frozenset(
    {
        "iscorrect",
        "correct",
        "correctanswer",
        "correctanswers",
        "correctchoice",
        "correctoption",
        "correctoptionid",
        "answer",
        "answers",
        "solution",
        "solutions",
        "puzzlesolution",
        "solutionsteps",
        "validatedanswer",
        "explanation",
    }
)

# Bound recursion so a pathologically nested JSON payload cannot exhaust the
# Python stack while a student request is being serialized.
_MAX_DEPTH = 50


def _normalize_key(key: Any) -> str:
    """Normalize a mapping key for comparison against the denylist."""
    return "".join(ch for ch in str(key).lower() if ch.isalnum())


def sanitize_student_payload(value: Any, _depth: int = 0) -> Any:
    """Recursively remove answer-revealing keys from a JSON-like payload.

    Lists and tuples are traversed, dicts are filtered, and all other values
    are returned unchanged. The function never mutates its input.
    """
    if _depth > _MAX_DEPTH:
        return {}
    if isinstance(value, dict):
        return {
            key: sanitize_student_payload(item, _depth + 1)
            for key, item in value.items()
            if _normalize_key(key) not in _ANSWER_KEY_NAMES
        }
    if isinstance(value, (list, tuple)):
        return [sanitize_student_payload(item, _depth + 1) for item in value]
    return value
