"""
API routes with proper request/response models, error handling, and rate limiting.
All business logic is delegated to the services layer.
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .db import get_db
from .schemas import (
    InterviewStartRequest, InterviewStartResponse,
    AnswerSubmitRequest, AnswerSubmitResponse,
    ReportResponse, HealthResponse, ErrorResponse,
)
from .services.interview_service import (
    start_interview, submit_answer, generate_report,
)
from .middleware.rate_limiter import limiter
from .llmops.token_tracker import token_tracker
from .llmops.cache import llm_cache
from .config import settings
from .prompts import list_prompts

import structlog

logger = structlog.get_logger(__name__)

router = APIRouter()


# ══════════════════════════════════════════════════════════════════
#  HEALTH & MONITORING
# ══════════════════════════════════════════════════════════════════


@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Health check endpoint for load balancers and monitoring."""
    return HealthResponse(
        status="healthy",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        database="connected",
        llm_provider=settings.PRIMARY_PROVIDER,
    )


@router.get("/metrics", tags=["System"])
async def get_metrics():
    """
    Observability endpoint — returns LLM usage metrics and cache stats.
    In production, gate this behind authentication.
    """
    return {
        "llm_usage": token_tracker.get_global_usage(),
        "cache": llm_cache.get_stats(),
        "recent_invocations": token_tracker.get_recent_records(limit=20),
    }


@router.get("/prompts", tags=["System"])
async def get_prompts():
    """List all available prompt templates and their versions."""
    return {"prompts": list_prompts()}


# ══════════════════════════════════════════════════════════════════
#  INTERVIEW FLOW
# ══════════════════════════════════════════════════════════════════


@router.post(
    "/start-interview",
    response_model=InterviewStartResponse,
    responses={500: {"model": ErrorResponse}},
    tags=["Interview"],
)
@limiter.limit("10/minute")
async def api_start_interview(
    request: Request,
    body: InterviewStartRequest,
    db: Session = Depends(get_db),
):
    """
    Start a new interview session.

    Creates a session, generates the first question using the AI host agent,
    and returns the session ID for subsequent interactions.
    """
    try:
        result = start_interview(
            role=body.role,
            experience=body.experience,
            db=db,
        )
        return InterviewStartResponse(**result)
    except Exception as e:
        logger.error(
            "start_interview_failed",
            error=str(e),
            role=body.role,
            experience=body.experience,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start interview: {str(e)}",
        )


@router.post(
    "/submit-answer",
    response_model=AnswerSubmitResponse,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Interview"],
)
@limiter.limit("20/minute")
async def api_submit_answer(
    request: Request,
    body: AnswerSubmitRequest,
    db: Session = Depends(get_db),
):
    """
    Submit an answer for the current interview step.

    Processes the candidate's response, advances the interview state,
    and generates the next question or marks the interview as complete.
    """
    try:
        result = submit_answer(
            session_id=body.session_id,
            answer=body.answer,
            db=db,
        )
        return AnswerSubmitResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(
            "submit_answer_failed",
            error=str(e),
            session_id=body.session_id,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process answer: {str(e)}",
        )


@router.get(
    "/report/{session_id}",
    response_model=ReportResponse,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Interview"],
)
@limiter.limit("5/minute")
async def api_get_report(
    request: Request,
    session_id: str,
    db: Session = Depends(get_db),
):
    """
    Generate and retrieve the interview performance report.

    Uses the multi-agent CrewAI system to evaluate answers,
    provide coaching feedback, and create a career roadmap.
    Falls back to direct LLM evaluation if CrewAI is unavailable.
    """
    try:
        result = generate_report(session_id=session_id, db=db)
        return ReportResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(
            "report_generation_failed",
            error=str(e),
            session_id=session_id,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate report: {str(e)}",
        )
