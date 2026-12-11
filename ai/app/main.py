"""FastAPI entry point for the UniResolve AI service."""

from fastapi import FastAPI

from app.engines.router import route_analysis
from app.schemas import AnalyzeRequest, AnalyzeResponse, ClarifyRequest

app = FastAPI(
    title="UniResolve AI",
    description="Student problem-understanding and department-routing AI service.",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status for monitoring and Spring Boot checks."""
    return {
        "status": "ok",
        "service": "onebridge-ai",
    }


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_problem(request: AnalyzeRequest) -> AnalyzeResponse:
    """Analyze a student's problem message and return structured department recommendations."""
    return route_analysis(request.message, request.mode)


@app.post("/clarify", response_model=AnalyzeResponse)
def clarify_problem(request: ClarifyRequest) -> AnalyzeResponse:
    """Re-analyze a student's problem after receiving follow-up clarification."""
    combined_message = f"{request.original_message.strip()} {request.clarification.strip()}".strip()
    return route_analysis(combined_message, request.mode)
