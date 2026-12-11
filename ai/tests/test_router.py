"""Mocked tests for Stage 9 AI routing and automatic fallback."""

import pytest

from app.engines.gemini_engine import GeminiEngineError
from app.engines.router import route_analysis
from app.main import analyze_problem, clarify_problem
from app.schemas import AnalyzeRequest, AnalyzeResponse, ClarifyRequest, ConcernItem


def _sample_gemini_response() -> AnalyzeResponse:
    return AnalyzeResponse(
        engine_used="gemini",
        status="completed",
        summary="Detected 1 concern for ACADEMIC.",
        concerns=[
            ConcernItem(
                concern_id="concern_1",
                description="Low attendance in DBMS",
                recommended_department="ACADEMIC",
                reason="Attendance issue",
                confidence=0.95,
            )
        ],
    )


def test_rules_mode_uses_rules_only() -> None:
    res = route_analysis("My attendance in DBMS semester 4 is low.", mode="rules")
    assert res.engine_used == "rules"
    assert res.status == "completed"
    assert res.concerns[0].recommended_department == "ACADEMIC"


def test_gemini_mode_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.engines.router.analyze_with_gemini", lambda msg: _sample_gemini_response())
    res = route_analysis("My DBMS attendance is low.", mode="gemini")
    assert res.engine_used == "gemini"
    assert res.status == "completed"
    assert res.error is None


def test_gemini_mode_failure_returns_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(msg: str) -> AnalyzeResponse:
        raise GeminiEngineError("Gemini service is temporarily unavailable (503).")

    monkeypatch.setattr("app.engines.router.analyze_with_gemini", _fail)
    res = route_analysis("My DBMS attendance is low.", mode="gemini")
    assert res.engine_used == "gemini"
    assert res.status == "error"
    assert "503" in (res.error or "")


def test_auto_mode_gemini_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.engines.router.analyze_with_gemini", lambda msg: _sample_gemini_response())
    res = route_analysis("My DBMS attendance is low.", mode="auto")
    assert res.engine_used == "gemini"
    assert res.status == "completed"


def test_auto_mode_gemini_failure_falls_back_to_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(msg: str) -> AnalyzeResponse:
        raise GeminiEngineError("Gemini request timed out.")

    monkeypatch.setattr("app.engines.router.analyze_with_gemini", _fail)
    res = route_analysis("My attendance in DBMS semester 4 is low.", mode="auto")
    assert res.engine_used == "rules"
    assert res.status == "completed"
    assert res.concerns[0].recommended_department == "ACADEMIC"


def test_auto_mode_missing_api_key_falls_back_to_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "")
    res = route_analysis("I did not receive my hall ticket for semester 5.", mode="auto")
    assert res.engine_used == "rules"
    assert res.status == "completed"
    assert res.concerns[0].recommended_department == "EXAMINATION"


def test_auto_mode_malformed_response_falls_back_to_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    def _bad(msg: str) -> AnalyzeResponse:
        raise GeminiEngineError("Gemini returned invalid structured JSON.")

    monkeypatch.setattr("app.engines.router.analyze_with_gemini", _bad)
    res = route_analysis("My post-matric scholarship is delayed.", mode="auto")
    assert res.engine_used == "rules"
    assert res.status == "completed"
    assert res.concerns[0].recommended_department == "WELFARE"


def test_api_endpoints_use_router(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(msg: str) -> AnalyzeResponse:
        raise RuntimeError("Unexpected network error")

    monkeypatch.setattr("app.engines.router.analyze_with_gemini", _fail)
    res = analyze_problem(AnalyzeRequest(message="My hall ticket is missing.", mode="auto"))
    assert res.engine_used == "rules"
    assert res.status == "needs_clarification"

    clarified = clarify_problem(
        ClarifyRequest(
            original_message="My hall ticket is missing.",
            clarification="For semester 5 final exam.",
            mode="auto",
        )
    )
    assert clarified.engine_used == "rules"
    assert clarified.status == "completed"
