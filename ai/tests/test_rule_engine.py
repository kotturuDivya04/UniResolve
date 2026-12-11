"""Unit tests for Stage 3 rule-based classification engine."""

from app.engines.rule_engine import classify_message, detect_concerns, generate_follow_up


def test_academic_classification() -> None:
    """Attendance and internal marks map to ACADEMIC."""
    matches = classify_message("My attendance is low and internal marks are missing.")
    assert len(matches) == 1
    assert matches[0].department == "ACADEMIC"
    assert "attendance" in matches[0].matched_keywords
    assert "internal marks" in matches[0].matched_keywords


def test_examination_classification() -> None:
    """Hall ticket and revaluation map to EXAMINATION."""
    matches = classify_message("I did not receive my hall ticket and need revaluation.")
    assert len(matches) == 1
    assert matches[0].department == "EXAMINATION"


def test_welfare_classification() -> None:
    """Scholarship and hostel issues map to WELFARE."""
    matches = classify_message("My scholarship is delayed and hostel room has a leak.")
    assert len(matches) == 1
    assert matches[0].department == "WELFARE"


def test_negation_is_ignored() -> None:
    """Negated keywords should not trigger a department."""
    matches = classify_message("This is not an exam issue, I have a hostel problem.")
    departments = [m.department for m in matches]
    assert departments == ["WELFARE"]


def test_irrelevant_or_empty_message() -> None:
    """Irrelevant or empty messages return no department matches."""
    assert classify_message("") == []
    assert classify_message("Hello, what is the weather today?") == []


def test_multiple_concerns_detected() -> None:
    """One message with three problems produces three distinct department concerns."""
    msg = (
        "My attendance is short, I did not get my hall ticket, "
        "and my scholarship payment is pending."
    )
    concerns = detect_concerns(msg)
    assert len(concerns) == 3
    assert [c.concern_id for c in concerns] == ["concern_1", "concern_2", "concern_3"]
    assert [c.department for c in concerns] == ["ACADEMIC", "EXAMINATION", "WELFARE"]


def test_duplicate_department_concerns_are_merged() -> None:
    """Multiple clauses for the same department merge into one concern."""
    msg = "My attendance is low and my internal marks are missing."
    concerns = detect_concerns(msg)
    assert len(concerns) == 1
    assert concerns[0].department == "ACADEMIC"
    assert "attendance" in concerns[0].matched_keywords
    assert "internal marks" in concerns[0].matched_keywords
    assert concerns[0].confidence >= 0.85


def test_follow_up_not_asked_when_clear() -> None:
    """Clear messages with sufficient details require no follow-up questions."""
    msg = "My attendance in DBMS semester 4 is below 75%."
    concerns = detect_concerns(msg)
    missing, questions, status = generate_follow_up(msg, concerns)
    assert status == "completed"
    assert missing == []
    assert questions == []


def test_follow_up_for_unclear_message() -> None:
    """Unclear or off-topic messages ask for clarification."""
    msg = "I have a problem, please help."
    concerns = detect_concerns(msg)
    missing, questions, status = generate_follow_up(msg, concerns)
    assert status == "needs_clarification"
    assert len(missing) == 1
    assert len(questions) == 1


def test_follow_up_for_missing_information() -> None:
    """Messages missing key context ask a targeted follow-up question."""
    msg = "My hall ticket is not generated."
    concerns = detect_concerns(msg)
    missing, questions, status = generate_follow_up(msg, concerns)
    assert status == "needs_clarification"
    assert "Examination name or subject" in missing
    assert len(questions) == 1


def test_follow_up_for_multiple_concerns() -> None:
    """Multiple concerns missing details generate one question per missing detail."""
    msg = "My attendance is low and my scholarship is delayed."
    concerns = detect_concerns(msg)
    missing, questions, status = generate_follow_up(msg, concerns)
    assert status == "needs_clarification"
    assert len(concerns) == 2
    assert len(questions) == 2


def test_follow_up_for_empty_message() -> None:
    """Empty messages ask the student to describe their problem."""
    concerns = detect_concerns("   ")
    missing, questions, status = generate_follow_up("   ", concerns)
    assert status == "needs_clarification"
    assert missing == ["Problem description"]
    assert len(questions) == 1


def test_follow_up_recognizes_state_government_scholarship() -> None:
    """Supplied 'state government scholarship' detail avoids repeated follow-up."""
    msg = "My state government scholarship payment is delayed."
    concerns = detect_concerns(msg)
    missing, questions, status = generate_follow_up(msg, concerns)
    assert status == "completed"
    assert missing == []
    assert questions == []
