"""Schema validation tests for OneBridge AI Pydantic models."""

import pytest
from pydantic import ValidationError

from app.schemas import AnalyzeRequest, AnalyzeResponse, ConcernItem


def test_valid_analyze_response_with_multiple_concerns() -> None:
    """AnalyzeResponse accepts valid multi-concern data and serializes to JSON."""
    response = AnalyzeResponse(
        engine_used="rules",
        status="completed",
        summary="Detected 2 concerns across ACADEMIC and EXAMINATION.",
        concerns=[
            ConcernItem(
                concern_id="concern_1",
                description="Low attendance in DBMS",
                recommended_department="ACADEMIC",
                reason="Matched academic keywords: attendance",
                confidence=0.8,
            ),
            ConcernItem(
                concern_id="concern_2",
                description="Hall ticket missing",
                recommended_department="EXAMINATION",
                reason="Matched examination keywords: hall ticket",
                confidence=0.85,
            ),
        ],
        missing_information=[],
        follow_up_questions=[],
        requires_human_review=True,
        requires_student_confirmation=True,
    )
    data = response.model_dump()
    assert data["engine_used"] == "rules"
    assert len(data["concerns"]) == 2
    assert data["concerns"][0]["recommended_department"] == "ACADEMIC"
    assert data["concerns"][1]["recommended_department"] == "EXAMINATION"


def test_invalid_department_raises_validation_error() -> None:
    """Only ACADEMIC, EXAMINATION, and WELFARE are allowed departments."""
    with pytest.raises(ValidationError):
        ConcernItem(
            concern_id="concern_1",
            description="Library book issue",
            recommended_department="LIBRARY",  # type: ignore[arg-type]
            reason="Matched library",
            confidence=0.8,
        )


def test_confidence_out_of_range_raises_validation_error() -> None:
    """Confidence must be between 0.0 and 1.0."""
    with pytest.raises(ValidationError):
        ConcernItem(
            concern_id="concern_1",
            description="Attendance issue",
            recommended_department="ACADEMIC",
            reason="Matched attendance",
            confidence=1.5,
        )


def test_analyze_request_defaults_to_auto_mode() -> None:
    """AnalyzeRequest defaults mode to 'auto'."""
    req = AnalyzeRequest(message="My scholarship is delayed.")
    assert req.mode == "auto"
