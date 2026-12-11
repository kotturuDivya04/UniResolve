"""Stage 12: End-to-End Integration Tests for OneBridge AI."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.config import get_gemini_model
from app.engines.gemini_engine import GeminiEngineError, analyze_with_gemini
from app.main import analyze_problem, clarify_problem, health_check
from app.schemas import AnalyzeRequest, AnalyzeResponse, ClarifyRequest, ConcernItem


# --- TASK 1: API FUNCTIONAL TESTING ---

def test_e2e_health_endpoint() -> None:
    res = health_check()
    assert res == {"status": "ok", "service": "onebridge-ai"}


def test_e2e_analyze_invalid_and_missing_fields() -> None:
    with pytest.raises(ValidationError):
        AnalyzeRequest()  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        AnalyzeRequest(message="test", mode="invalid_mode")  # type: ignore[arg-type]


def test_e2e_clarify_missing_fields() -> None:
    with pytest.raises(ValidationError):
        ClarifyRequest(original_message="test")  # type: ignore[call-arg]


def test_e2e_analyze_empty_and_unexpected_input() -> None:
    empty_res = analyze_problem(AnalyzeRequest(message="", mode="rules"))
    assert empty_res.status == "needs_clarification"
    assert empty_res.concerns == []
    assert len(empty_res.follow_up_questions) >= 1

    gibberish_res = analyze_problem(AnalyzeRequest(message="asdfghjkl 12345 !@#", mode="rules"))
    assert gibberish_res.status == "needs_clarification"
    assert gibberish_res.concerns == []


# --- TASK 2: REALISTIC STUDENT SCENARIOS ---

@pytest.mark.parametrize(
    "message,expected_status,expected_dept",
    [
        ("Fee payment completed but portal shows pending.", "needs_clarification", None),
        ("Hall ticket not generated for semester 5.", "completed", "EXAMINATION"),
        ("Internal marks displayed incorrectly for DBMS.", "completed", "ACADEMIC"),
        ("I need a bonafide certificate.", "needs_clarification", None),
        ("What is my scholarship application status?", "needs_clarification", "WELFARE"),
        ("Student ID card not received yet.", "needs_clarification", None),
        ("I am facing an issue, please help.", "needs_clarification", None),
        ("My attendance is low.", "needs_clarification", "ACADEMIC"),
    ],
)
def test_e2e_realistic_student_scenarios(
    message: str, expected_status: str, expected_dept: str | None
) -> None:
    res = analyze_problem(AnalyzeRequest(message=message, mode="rules"))
    assert isinstance(res, AnalyzeResponse)
    assert res.engine_used == "rules"
    assert res.status == expected_status
    if expected_dept is not None:
        assert len(res.concerns) >= 1
        assert res.concerns[0].recommended_department == expected_dept
    else:
        assert res.concerns == []


# --- TASK 3: CLARIFICATION FLOW ---

def test_e2e_clarification_flow_preserves_context() -> None:
    initial = analyze_problem(
        AnalyzeRequest(message="My examination issue is not resolved.", mode="rules")
    )
    assert initial.status == "needs_clarification"
    assert initial.concerns[0].recommended_department == "EXAMINATION"
    assert len(initial.follow_up_questions) == 1

    clarified = clarify_problem(
        ClarifyRequest(
            original_message="My examination issue is not resolved.",
            clarification="My semester 5 revaluation result is still pending.",
            mode="rules",
        )
    )
    assert clarified.status == "completed"
    assert clarified.concerns[0].recommended_department == "EXAMINATION"
    assert "examination" in clarified.concerns[0].description.lower()
    assert "revaluation" in clarified.concerns[0].description.lower()
    assert clarified.follow_up_questions == []


# --- TASK 4 & 5: GEMINI ENGINE & AUTOMATIC FALLBACK ---

def test_e2e_model_config_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert get_gemini_model() == "gemini-3.5-flash-lite"


def test_e2e_gemini_errors_and_auto_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. Successful Gemini response in auto mode
    gemini_ok = AnalyzeResponse(
        engine_used="gemini",
        status="completed",
        summary="Detected 1 concern for ACADEMIC.",
        concerns=[
            ConcernItem(
                concern_id="concern_1",
                description="Internal marks displayed incorrectly",
                recommended_department="ACADEMIC",
                reason="Internal marks issue",
                confidence=0.95,
            )
        ],
    )
    monkeypatch.setattr("app.engines.router.analyze_with_gemini", lambda msg: gemini_ok)
    res_ok = analyze_problem(
        AnalyzeRequest(message="Internal marks displayed incorrectly for DBMS.", mode="auto")
    )
    assert res_ok.engine_used == "gemini"
    assert res_ok.status == "completed"

    # 2. Gemini 503 / timeout / unexpected failure -> auto fallback to rules
    for err in (
        GeminiEngineError("Gemini service is temporarily unavailable (503)."),
        GeminiEngineError("Gemini request timed out."),
        RuntimeError("Unexpected response"),
    ):
        def _raise(msg: str, e: Exception = err) -> AnalyzeResponse:
            raise e

        monkeypatch.setattr("app.engines.router.analyze_with_gemini", _raise)
        res_fallback = analyze_problem(
            AnalyzeRequest(message="Hall ticket not generated for semester 5.", mode="auto")
        )
        assert res_fallback.engine_used == "rules"
        assert res_fallback.status == "completed"
        assert res_fallback.concerns[0].recommended_department == "EXAMINATION"
        assert res_fallback.error is None

    # 3. Direct Gemini mode with malformed response raises GeminiEngineError
    bad_client = MagicMock()
    bad_client.models.generate_content.return_value = SimpleNamespace(text="not json")
    with pytest.raises(GeminiEngineError, match="invalid structured JSON"):
        analyze_with_gemini("Attendance issue", client=bad_client)
