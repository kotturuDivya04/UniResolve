
from app.main import analyze_problem, app, clarify_problem
from app.schemas import AnalyzeRequest, AnalyzeResponse, ClarifyRequest


def test_api_routes_registered() -> None:
    """GET /health, POST /analyze, and POST /clarify are registered."""
    routes = {route.path: route.methods for route in app.routes}
    assert "GET" in routes["/health"]
    assert "POST" in routes["/analyze"]
    assert "POST" in routes["/clarify"]


def test_analyze_attendance_shortage() -> None:
    res = analyze_problem(AnalyzeRequest(message="My attendance in DBMS semester 4 is below 75%."))
    assert isinstance(res, AnalyzeResponse)
    assert res.engine_used == "rules"
    assert res.status == "completed"
    assert len(res.concerns) == 1
    assert res.concerns[0].recommended_department == "ACADEMIC"


def test_analyze_hall_ticket_not_received() -> None:
    res = analyze_problem(AnalyzeRequest(message="I did not receive my hall ticket for semester 5."))
    assert res.status == "completed"
    assert len(res.concerns) == 1
    assert res.concerns[0].recommended_department == "EXAMINATION"


def test_analyze_scholarship_delay() -> None:
    res = analyze_problem(AnalyzeRequest(message="My post-matric scholarship is delayed."))
    assert res.status == "completed"
    assert len(res.concerns) == 1
    assert res.concerns[0].recommended_department == "WELFARE"


def test_analyze_hostel_maintenance() -> None:
    res = analyze_problem(AnalyzeRequest(message="There is a water leak in hostel room 204."))
    assert res.status == "completed"
    assert len(res.concerns) == 1
    assert res.concerns[0].recommended_department == "WELFARE"


def test_analyze_attendance_and_exam_eligibility() -> None:
    res = analyze_problem(
        AnalyzeRequest(
            message="My attendance in Java semester 3 is low and my exam registration is blocked."
        )
    )
    assert len(res.concerns) == 2
    depts = [c.recommended_department for c in res.concerns]
    assert depts == ["ACADEMIC", "EXAMINATION"]


def test_analyze_scholarship_and_fee_difficulty() -> None:
    res = analyze_problem(
        AnalyzeRequest(
            message="My NSP scholarship is pending and I need fee reimbursement."
        )
    )
    assert res.status == "completed"
    assert len(res.concerns) == 1
    assert res.concerns[0].recommended_department == "WELFARE"


def test_analyze_unclear_and_empty_messages() -> None:
    unclear = analyze_problem(AnalyzeRequest(message="I need help with something."))
    assert unclear.status == "needs_clarification"
    assert unclear.concerns == []
    assert len(unclear.follow_up_questions) == 1

    empty = analyze_problem(AnalyzeRequest(message="   "))
    assert empty.status == "needs_clarification"
    assert empty.concerns == []
    assert len(empty.follow_up_questions) == 1


def test_clarify_updates_analysis() -> None:
    first = analyze_problem(AnalyzeRequest(message="My hall ticket is missing."))
    assert first.status == "needs_clarification"
    assert len(first.follow_up_questions) == 1

    clarified = clarify_problem(
        ClarifyRequest(
            original_message="My hall ticket is missing.",
            clarification="It is for semester 5 final exam.",
        )
    )
    assert clarified.status == "completed"
    assert clarified.concerns[0].recommended_department == "EXAMINATION"
    assert clarified.follow_up_questions == []
