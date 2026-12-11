"""Mocked unit and API tests for Stage 8 Gemini AI integration."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.engines.gemini_engine import GeminiEngineError, analyze_with_gemini
from app.main import analyze_problem
from app.schemas import AnalyzeRequest, AnalyzeResponse, ConcernItem


def _make_mock_client(response_text: str) -> MagicMock:
    client = MagicMock()
    client.models.generate_content.return_value = SimpleNamespace(text=response_text)
    return client


def test_gemini_valid_multiple_concerns() -> None:
    """Gemini engine parses valid multi-concern JSON into AnalyzeResponse."""
    payload = AnalyzeResponse(
        engine_used="gemini",
        status="completed",
        summary="Detected 2 concerns for ACADEMIC and EXAMINATION.",
        concerns=[
            ConcernItem(
                concern_id="concern_1",
                description="Low attendance in DBMS",
                recommended_department="ACADEMIC",
                reason="Attendance issue",
                confidence=0.92,
            ),
            ConcernItem(
                concern_id="concern_2",
                description="Hall ticket not received",
                recommended_department="EXAMINATION",
                reason="Hall ticket issue",
                confidence=0.95,
            ),
        ],
    ).model_dump_json()

    res = analyze_with_gemini(
        "My DBMS attendance is low and I didn't get my hall ticket.",
        client=_make_mock_client(payload),
    )
    assert res.engine_used == "gemini"
    assert res.status == "completed"
    assert len(res.concerns) == 2
    assert res.concerns[0].recommended_department == "ACADEMIC"
    assert res.concerns[1].recommended_department == "EXAMINATION"


def test_gemini_unclear_message() -> None:
    """Gemini engine handles unclear messages with needs_clarification."""
    payload = AnalyzeResponse(
        engine_used="gemini",
        status="needs_clarification",
        summary="Message is unclear.",
        concerns=[],
        missing_information=["Specific problem"],
        follow_up_questions=["Could you clarify your academic, exam, or welfare issue?"],
    ).model_dump_json()

    res = analyze_with_gemini("I need help.", client=_make_mock_client(payload))
    assert res.status == "needs_clarification"
    assert res.concerns == []
    assert len(res.follow_up_questions) == 1


def test_gemini_malformed_json_raises_error() -> None:
    """Malformed JSON from Gemini raises GeminiEngineError."""
    with pytest.raises(GeminiEngineError, match="invalid structured JSON"):
        analyze_with_gemini("Attendance issue", client=_make_mock_client("{bad json"))


def test_gemini_missing_api_key_raises_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Missing GEMINI_API_KEY raises GeminiEngineError."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(GeminiEngineError, match="GEMINI_API_KEY is not configured"):
        analyze_with_gemini("My hall ticket is missing.")


def test_gemini_api_failure_returns_safe_error_in_api(monkeypatch: pytest.MonkeyPatch) -> None:
    """API failures (e.g., 503) return status='error' without exposing secrets."""
    def _fail(*args: object, **kwargs: object) -> AnalyzeResponse:
        raise GeminiEngineError("Gemini service is temporarily unavailable (503).")

    monkeypatch.setattr("app.engines.router.analyze_with_gemini", _fail)
    res = analyze_problem(AnalyzeRequest(message="Hall ticket missing", mode="gemini"))
    assert res.engine_used == "gemini"
    assert res.status == "error"
    assert "503" in (res.error or "")
