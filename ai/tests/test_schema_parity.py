"""Stage 10 tests: Verify both engines return the exact same AnalyzeResponse structure."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from app.engines.gemini_engine import analyze_with_gemini
from app.engines.rule_engine import analyze_with_rules
from app.schemas import AnalyzeResponse, ConcernItem


def test_both_engines_return_identical_schema_structure() -> None:
    """Rules and Gemini engines return the exact same JSON keys and types."""
    message = "My attendance in DBMS semester 4 is low and my hall ticket is missing."

    rules_res = analyze_with_rules(message)

    gemini_payload = AnalyzeResponse(
        engine_used="gemini",
        status="needs_clarification",
        summary="Detected 2 concerns for ACADEMIC and EXAMINATION.",
        concerns=[
            ConcernItem(
                concern_id="concern_1",
                description="Low attendance in DBMS semester 4",
                recommended_department="ACADEMIC",
                reason="Attendance issue",
                confidence=0.9,
            ),
            ConcernItem(
                concern_id="concern_2",
                description="Hall ticket is missing",
                recommended_department="EXAMINATION",
                reason="Hall ticket issue",
                confidence=0.92,
            ),
        ],
        missing_information=["Examination name or subject"],
        follow_up_questions=["Which examination is the hall ticket for?"],
    ).model_dump_json()

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(text=gemini_payload)
    gemini_res = analyze_with_gemini(message, client=mock_client)

    rules_dict = rules_res.model_dump()
    gemini_dict = gemini_res.model_dump()

    assert set(rules_dict.keys()) == set(gemini_dict.keys())
    assert rules_res.engine_used == "rules"
    assert gemini_res.engine_used == "gemini"
    assert set(rules_dict["concerns"][0].keys()) == set(gemini_dict["concerns"][0].keys())
