"""Common Pydantic schemas for UniResolve AI requests and responses."""

from typing import Literal

from pydantic import BaseModel, Field

Department = Literal["ACADEMIC", "EXAMINATION", "WELFARE"]
EngineType = Literal["rules", "gemini"]
AIMode = Literal["rules", "gemini", "auto"]
ProcessingStatus = Literal["completed", "needs_clarification", "error"]


class AnalyzeRequest(BaseModel):
    """Input payload for analyzing a student's problem message."""

    message: str = Field(..., description="Student problem description in English.")
    mode: AIMode = Field(
        default="auto",
        description="Engine mode: 'rules', 'gemini', or 'auto' (Gemini with rule fallback).",
    )


class ClarifyRequest(BaseModel):
    """Input payload for submitting follow-up clarification from the student."""

    original_message: str = Field(..., description="Initial student message.")
    clarification: str = Field(..., description="Student's answer to follow-up questions.")
    mode: AIMode = Field(
        default="auto",
        description="Engine mode: 'rules', 'gemini', or 'auto'.",
    )


class ConcernItem(BaseModel):
    """A single detected student concern and its recommended department."""

    concern_id: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    recommended_department: Department
    reason: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)


class AnalyzeResponse(BaseModel):
    """Common structured JSON response returned by both Rules and Gemini engines."""

    engine_used: EngineType
    status: ProcessingStatus
    summary: str
    concerns: list[ConcernItem] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    requires_human_review: bool = True
    requires_student_confirmation: bool = True
    error: str | None = None
