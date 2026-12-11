"""AI routing and automatic fallback between Gemini and the rule-based engine."""

import logging

from app.engines.gemini_engine import GeminiEngineError, analyze_with_gemini
from app.engines.rule_engine import analyze_with_rules
from app.schemas import AIMode, AnalyzeResponse

logger = logging.getLogger("onebridge.router")


def route_analysis(message: str, mode: AIMode = "auto") -> AnalyzeResponse:
    """Route a student message to the selected engine with safe auto-fallback.

    - 'rules': Use only the rule-based engine.
    - 'gemini': Use only Gemini; return a safe error response if it fails.
    - 'auto': Try Gemini first; on any failure, automatically fall back to rules.
    """
    if mode == "rules":
        logger.info("Rules mode selected. Final engine selected: rules")
        return analyze_with_rules(message)

    if mode == "gemini":
        logger.info("Gemini mode started. Gemini invocation attempted.")
        try:
            result = analyze_with_gemini(message)
            logger.info("Gemini succeeded. Final engine selected: gemini")
            return result
        except GeminiEngineError as exc:
            logger.warning("Gemini failed: %s. Final engine selected: gemini (error)", exc)
            return AnalyzeResponse(
                engine_used="gemini",
                status="error",
                summary="Gemini AI could not process the request.",
                concerns=[],
                missing_information=[],
                follow_up_questions=[],
                requires_human_review=True,
                requires_student_confirmation=True,
                error=str(exc),
            )
        except Exception as exc:
            logger.warning(
                "Gemini failed with unexpected %s. Final engine selected: gemini (error)",
                type(exc).__name__,
            )
            return AnalyzeResponse(
                engine_used="gemini",
                status="error",
                summary="Gemini AI could not process the request.",
                concerns=[],
                missing_information=[],
                follow_up_questions=[],
                requires_human_review=True,
                requires_student_confirmation=True,
                error=f"Unexpected error while calling Gemini AI ({type(exc).__name__}).",
            )

    # mode == "auto"
    logger.info("Auto mode started. Gemini invocation attempted.")
    try:
        result = analyze_with_gemini(message)
        logger.info("Gemini succeeded. Final engine selected: gemini")
        return result
    except Exception as exc:
        logger.warning(
            "Gemini failed (%s: %s). Rule engine fallback started.",
            type(exc).__name__,
            exc,
        )
        fallback_result = analyze_with_rules(message)
        logger.info("Final engine selected: rules")
        return fallback_result
