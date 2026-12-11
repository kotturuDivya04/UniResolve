"""Engine B: Google Gemini AI problem-understanding and department-routing engine."""

import logging

from google import genai
from google.genai import types
from pydantic import ValidationError

from app.config import get_gemini_api_key, get_gemini_model
from app.schemas import AnalyzeResponse

logger = logging.getLogger("onebridge.gemini")

SYSTEM_PROMPT = """You are UniResolve AI, a student problem-understanding and department-routing assistant.
Analyze the student's English message and return structured JSON matching the AnalyzeResponse schema.

Rules:
1. There are ONLY three valid departments:
   - ACADEMIC: attendance, academic performance, internal marks, coursework, subject issues, academic records.
   - EXAMINATION: hall tickets, exam registration, examination fees, results, marks discrepancies, exam timetable, revaluation.
   - WELFARE: scholarships, financial assistance, fee reimbursement, hostel issues, student welfare.
2. Identify one or multiple separate concerns if the student mentions multiple problems.
3. Never invent concerns or departments. If the message is empty, irrelevant, or unclear, set status to "needs_clarification", concerns to [], and ask a clear follow-up question.
4. Only ask follow-up questions when essential information (such as subject, semester, exam name, or hostel/scholarship detail) is missing.
5. Always set engine_used to "gemini", requires_human_review to true, and requires_student_confirmation to true.
"""


class GeminiEngineError(Exception):
    """Raised when Gemini AI cannot process a request."""


def _classify_gemini_error(exc: Exception) -> str:
    """Convert raw SDK exceptions into safe, diagnostic error messages."""
    exc_type = type(exc).__name__
    msg = str(exc).lower()
    if "404" in msg or "not_found" in msg or "not found" in msg:
        return f"Gemini model not found or unavailable (404, {exc_type}). Check GEMINI_MODEL."
    if "api key" in msg or "permission" in msg or "401" in msg or "403" in msg:
        return f"Gemini authentication failed ({exc_type}). Please check GEMINI_API_KEY configuration."
    if "429" in msg or "quota" in msg or "rate" in msg:
        return f"Gemini quota or rate limit reached (429, {exc_type}). Please try again later."
    if "503" in msg or "unavailable" in msg:
        return f"Gemini service is temporarily unavailable (503, {exc_type})."
    if "timeout" in msg or "timed out" in msg:
        return f"Gemini request timed out ({exc_type})."
    return f"Gemini AI failed ({exc_type})."


def analyze_with_gemini(message: str, client: genai.Client | None = None) -> AnalyzeResponse:
    """Analyze a student message using the official Google Gen AI SDK."""
    if not message.strip():
        return AnalyzeResponse(
            engine_used="gemini",
            status="needs_clarification",
            summary="No problem description was provided.",
            concerns=[],
            missing_information=["Problem description"],
            follow_up_questions=[
                "Please describe the issue you are facing so I can route it to the right department."
            ],
            requires_human_review=True,
            requires_student_confirmation=True,
        )

    if client is None:
        api_key = get_gemini_api_key()
        if not api_key or api_key == "your_gemini_api_key_here":
            raise GeminiEngineError("GEMINI_API_KEY is not configured.")
        client = genai.Client(api_key=api_key)

    model_name = get_gemini_model()

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=message,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=AnalyzeResponse,
                temperature=0.1,
            ),
        )
    except Exception as exc:
        safe_err = _classify_gemini_error(exc)
        logger.warning("Gemini API error: model=%s error=%s", model_name, safe_err)
        raise GeminiEngineError(safe_err) from exc

    raw_text = getattr(response, "text", None)
    if not raw_text:
        raise GeminiEngineError("Gemini returned an empty response.")

    try:
        parsed = AnalyzeResponse.model_validate_json(raw_text)
    except ValidationError as exc:
        raise GeminiEngineError("Gemini returned invalid structured JSON.") from exc

    return parsed.model_copy(update={"engine_used": "gemini"})
