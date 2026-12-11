"""Engine A: Rule-based student problem classification engine."""

import re
from dataclasses import dataclass

from app.schemas import AnalyzeResponse, ConcernItem

DEPARTMENTS = ("ACADEMIC", "EXAMINATION", "WELFARE")

# Keyword/phrase rules mapped to each department.
# Longer, more specific phrases are listed first.
DEPARTMENT_RULES: dict[str, tuple[str, ...]] = {
    "ACADEMIC": (
        "internal marks",
        "academic performance",
        "academic record",
        "academic records",
        "attendance",
        "coursework",
        "subject issue",
        "subject change",
        "syllabus",
        "assignment",
        "lecture",
        "lab",
        "faculty",
        "cgpa",
        "grade",
    ),
    "EXAMINATION": (
        "hall ticket",
        "admit card",
        "exam registration",
        "examination fee",
        "exam fee",
        "exam timetable",
        "examination timetable",
        "marks discrepancy",
        "revaluation",
        "rechecking",
        "supplementary",
        "result",
        "results",
        "exam",
        "examination",
    ),
    "WELFARE": (
        "fee reimbursement",
        "financial assistance",
        "student welfare",
        "scholarship",
        "hostel",
        "mess",
        "warden",
        "stipend",
        "financial aid",
        "welfare",
        "room",
    ),
}

NEGATION_PREFIXES = (
    "not ",
    "no ",
    "never ",
    "without ",
    "don't have ",
    "do not have ",
    "isn't ",
    "is not ",
    "aren't ",
    "are not ",
)


@dataclass
class RuleMatch:
    """Represents a single department match from the rule engine."""

    department: str
    matched_keywords: list[str]
    reason: str


def _is_negated(text: str, match_start: int) -> bool:
    """Return True if a negation phrase appears immediately before the match."""
    window_start = max(0, match_start - 25)
    prefix = text[window_start:match_start].lower()
    neg_pattern = (
        r"(?:not|no|never|without|don't have|do not have|isn't|is not|aren't|are not)"
        r"\s+(?:an?\s+|any\s+|the\s+)?$"
    )
    return bool(re.search(neg_pattern, prefix))


@dataclass
class DetectedConcern:
    """Represents a single deduplicated student concern with a department recommendation."""

    concern_id: str
    description: str
    department: str
    reason: str
    confidence: float
    matched_keywords: list[str]


def _split_clauses(message: str) -> list[str]:
    """Split a student message into smaller clauses for multi-concern detection."""
    parts = re.split(r"[.!?\n]+|\b(?:and|also|but|plus)\b|,", message, flags=re.IGNORECASE)
    return [part.strip() for part in parts if part.strip()]


def detect_concerns(message: str) -> list[DetectedConcern]:
    """Detect one or more distinct concerns in a student message without duplicates."""
    clauses = _split_clauses(message)
    if not clauses:
        return []

    # Group matched clauses by department to prevent duplicate department concerns
    grouped: dict[str, dict[str, object]] = {}

    for clause in clauses:
        matches = classify_message(clause)
        for match in matches:
            if match.department not in grouped:
                grouped[match.department] = {
                    "clauses": [clause],
                    "keywords": list(match.matched_keywords),
                }
            else:
                entry = grouped[match.department]
                if clause not in entry["clauses"]:  # type: ignore[operator]
                    entry["clauses"].append(clause)  # type: ignore[union-attr]
                for kw in match.matched_keywords:
                    if kw not in entry["keywords"]:  # type: ignore[operator]
                        entry["keywords"].append(kw)  # type: ignore[union-attr]

    concerns: list[DetectedConcern] = []
    for idx, (department, data) in enumerate(grouped.items(), start=1):
        keywords: list[str] = data["keywords"]  # type: ignore[assignment]
        clause_list: list[str] = data["clauses"]  # type: ignore[assignment]
        confidence = min(0.95, 0.70 + 0.10 * len(keywords))
        concerns.append(
            DetectedConcern(
                concern_id=f"concern_{idx}",
                description="; ".join(clause_list),
                department=department,
                reason=f"Matched {department.lower()} keywords: {', '.join(keywords)}",
                confidence=round(confidence, 2),
                matched_keywords=keywords,
            )
        )

    return concerns


_DETAIL_PATTERNS: dict[str, tuple[str, str, str]] = {
    "ACADEMIC": (
        r"\b(?:sem|semester|subject|course|dbms|math|physics|java|python|cs\d+)\b",
        "Subject or semester",
        "Which subject or semester is this academic issue related to?",
    ),
    "EXAMINATION": (
        r"\b(?:sem|semester|midterm|final|endsem|supplementary|subject|dbms|math)\b",
        "Examination name or subject",
        "Which examination or subject is this regarding?",
    ),
    "WELFARE": (
        r"\b(?:room\s*\d+|block\s*[a-z0-9]+|mess|water|electricity|post[- ]?matric|pre[- ]?matric|merit|nsp|state\s+government|central\s+government|government)\b",
        "Specific hostel or scholarship detail",
        "Could you share the specific detail (such as hostel room/block or scholarship name)?",
    ),
}


def generate_follow_up(
    message: str, concerns: list[DetectedConcern]
) -> tuple[list[str], list[str], str]:
    """Identify missing information and generate only necessary follow-up questions.

    Returns (missing_info, follow_up_questions, status).
    """
    cleaned = message.strip().lower()
    if not cleaned:
        return (
            ["Problem description"],
            ["Please describe the issue you are facing so I can route it to the right department."],
            "needs_clarification",
        )

    if not concerns:
        return (
            ["Specific academic, examination, or welfare concern"],
            [
                "Could you clarify whether your issue is related to academics "
                "(attendance/marks), examinations (hall ticket/results), "
                "or student welfare (scholarship/hostel)?"
            ],
            "needs_clarification",
        )

    missing_info: list[str] = []
    questions: list[str] = []

    for concern in concerns:
        pattern, missing_label, question = _DETAIL_PATTERNS[concern.department]
        if not re.search(pattern, concern.description.lower()):
            if missing_label not in missing_info:
                missing_info.append(missing_label)
            if question not in questions:
                questions.append(question)

    status = "needs_clarification" if questions else "completed"
    return missing_info, questions, status


def analyze_with_rules(message: str) -> AnalyzeResponse:
    """Run the full rule-based pipeline and return the common AnalyzeResponse."""
    concerns = detect_concerns(message)
    missing_info, questions, status = generate_follow_up(message, concerns)

    concern_items = [
        ConcernItem(
            concern_id=c.concern_id,
            description=c.description,
            recommended_department=c.department,  # type: ignore[arg-type]
            reason=c.reason,
            confidence=c.confidence,
        )
        for c in concerns
    ]

    if not concern_items:
        summary = "No clear academic, examination, or welfare concern was detected."
    else:
        depts = ", ".join(c.recommended_department for c in concern_items)
        summary = f"Detected {len(concern_items)} concern(s) for {depts}."

    return AnalyzeResponse(
        engine_used="rules",
        status=status,  # type: ignore[arg-type]
        summary=summary,
        concerns=concern_items,
        missing_information=missing_info,
        follow_up_questions=questions,
        requires_human_review=True,
        requires_student_confirmation=True,
    )


def classify_message(message: str) -> list[RuleMatch]:
    """Classify a student message into one or more departments using keyword rules.

    Handles basic negation and avoids duplicate department matches.
    """
    cleaned = message.strip().lower()
    if not cleaned:
        return []

    matches: list[RuleMatch] = []

    for department in DEPARTMENTS:
        matched_keywords: list[str] = []
        for phrase in DEPARTMENT_RULES[department]:
            pattern = rf"\b{re.escape(phrase)}\b"
            for found in re.finditer(pattern, cleaned):
                if not _is_negated(cleaned, found.start()):
                    if phrase not in matched_keywords:
                        matched_keywords.append(phrase)
                    break

        if matched_keywords:
            reason = f"Matched {department.lower()} keywords: {', '.join(matched_keywords)}"
            matches.append(
                RuleMatch(
                    department=department,
                    matched_keywords=matched_keywords,
                    reason=reason,
                )
            )

    return matches
