"""Unit tests for matcher engine helpers."""

from app.matcher.engine import (
    AUTO_MERGE_MIN,
    REVIEW_MIN,
    _normalize_name,
    needs_review,
    should_auto_merge,
)


def test_normalize_name_collapses_whitespace() -> None:
    assert _normalize_name("  Arc'teryx   Alpha SV  ") == "arc'teryx alpha sv"


def test_should_auto_merge_boundary() -> None:
    assert should_auto_merge(90.0) is True
    assert should_auto_merge(89.9) is False


def test_needs_review_boundary() -> None:
    assert needs_review(70.0) is True
    assert needs_review(89.9) is True
    assert needs_review(90.0) is False
    assert needs_review(69.9) is False
