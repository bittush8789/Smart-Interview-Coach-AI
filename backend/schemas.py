"""
Pydantic request/response schemas with strict validation and sanitization.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
import re
import html


def _sanitize(value: str) -> str:
    """Strip HTML tags and escape special characters to prevent XSS."""
    clean = re.sub(r"<[^>]+>", "", value)
    return html.escape(clean.strip())


# ── Request Models ────────────────────────────────────────────────


class InterviewStartRequest(BaseModel):
    """Validated request to begin an interview session."""
    role: str = Field(
        ...,
        min_length=2,
        max_length=100,
        examples=["DevOps Engineer"],
        description="Target job role for the interview",
    )
    experience: str = Field(
        ...,
        min_length=2,
        max_length=50,
        examples=["Senior"],
        description="Candidate experience level",
    )

    @field_validator("role", "experience", mode="before")
    @classmethod
    def sanitize_input(cls, v: str) -> str:
        return _sanitize(v)


class AnswerSubmitRequest(BaseModel):
    """Validated request to submit an interview answer."""
    session_id: str = Field(
        ...,
        min_length=36,
        max_length=36,
        pattern=r"^[a-f0-9\-]{36}$",
        description="UUID v4 session identifier",
    )
    answer: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Candidate's answer text",
    )

    @field_validator("answer", mode="before")
    @classmethod
    def sanitize_answer(cls, v: str) -> str:
        return _sanitize(v)


# ── Response Models ───────────────────────────────────────────────


class InterviewStartResponse(BaseModel):
    """Response after successfully starting an interview."""
    session_id: str
    question: str
    step: int
    total_steps: int
    agent_type: str


class AnswerSubmitResponse(BaseModel):
    """Response after submitting an answer."""
    status: str
    next_question: Optional[str] = None
    step: Optional[int] = None
    total_steps: Optional[int] = None
    agent_type: Optional[str] = None
    message: Optional[str] = None


class ReportResponse(BaseModel):
    """Final interview performance report."""
    session_id: str
    role: str
    experience: str
    overall_score: Optional[int] = None
    report: str
    tokens_used: int = 0
    latency_ms: float = 0.0


class HealthResponse(BaseModel):
    """API health check response."""
    status: str
    version: str
    environment: str
    database: str
    llm_provider: str


class ErrorResponse(BaseModel):
    """Standard error response format."""
    error: str
    detail: Optional[str] = None
    request_id: Optional[str] = None
