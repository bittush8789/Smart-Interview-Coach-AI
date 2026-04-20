"""
Interview business logic — decoupled from HTTP layer.
All interview state management and orchestration lives here.
"""

import uuid
import time
import structlog
from sqlalchemy.orm import Session

from ..models import InterviewSession, InterviewAnswer, InterviewReport, InterviewStatus, AgentType
from ..prompts import (
    INTERVIEW_HOST, HR_FOLLOWUP, TECHNICAL_QUESTION,
    TECHNICAL_DEVOPS, CODING_CHALLENGE,
)
from .llm_service import call_llm, get_llm_for_crew
from ..config import settings

logger = structlog.get_logger(__name__)


def start_interview(role: str, experience: str, db: Session) -> dict:
    """
    Create a new interview session and generate the first question.
    """
    session_id = str(uuid.uuid4())

    # Create session record
    session = InterviewSession(
        id=session_id,
        role=role,
        experience=experience,
        current_step=1,
        total_steps=settings.INTERVIEW_TOTAL_STEPS,
        status=InterviewStatus.STARTED,
    )
    db.add(session)
    db.flush()  # Get the ID without committing

    # Generate welcome + first question
    prompt = INTERVIEW_HOST.render(role=role, experience=experience)
    result = call_llm(prompt, session_id=session_id, step=1)

    # Update session with provider info
    session.llm_provider_used = result["provider"]
    session.total_tokens_used = result["tokens_used"]
    session.total_latency_ms = result["latency_ms"]

    # Store the question in answers table for tracking
    answer_record = InterviewAnswer(
        session_id=session_id,
        step_number=1,
        agent_type=AgentType.HOST,
        question=result["content"],
        answer="",  # Will be filled when candidate responds
    )
    db.add(answer_record)
    db.commit()

    logger.info(
        "interview_started",
        session_id=session_id,
        role=role,
        experience=experience,
        provider=result["provider"],
    )

    return {
        "session_id": session_id,
        "question": result["content"],
        "step": 1,
        "total_steps": settings.INTERVIEW_TOTAL_STEPS,
        "agent_type": AgentType.HOST.value,
    }


def submit_answer(session_id: str, answer: str, db: Session) -> dict:
    """
    Process a candidate's answer and generate the next question or complete the interview.
    """
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id
    ).first()

    if not session:
        raise ValueError("Session not found")

    if session.status == InterviewStatus.COMPLETED:
        raise ValueError("Interview already completed")

    current_step = session.current_step
    agent_type = _get_agent_type(current_step)

    # Update the current step's answer
    existing_answer = db.query(InterviewAnswer).filter(
        InterviewAnswer.session_id == session_id,
        InterviewAnswer.step_number == current_step,
    ).first()

    if existing_answer:
        existing_answer.answer = answer
    else:
        # Create new record if somehow missing
        new_answer = InterviewAnswer(
            session_id=session_id,
            step_number=current_step,
            agent_type=agent_type,
            answer=answer,
        )
        db.add(new_answer)

    # Advance step
    next_step = current_step + 1
    session.current_step = next_step
    session.status = InterviewStatus.IN_PROGRESS

    if next_step > session.total_steps:
        # Interview complete
        session.status = InterviewStatus.COMPLETED
        db.commit()

        logger.info("interview_completed", session_id=session_id)
        return {
            "status": "completed",
            "message": "Interview finished! Generating your performance report...",
        }

    # Generate next question
    prompt = _build_question_prompt(next_step, session.role, session.experience)
    next_agent_type = _get_agent_type(next_step)

    result = call_llm(prompt, session_id=session_id, step=next_step)

    # Track metrics
    session.total_tokens_used = (session.total_tokens_used or 0) + result["tokens_used"]
    session.total_latency_ms = (session.total_latency_ms or 0) + result["latency_ms"]

    # Store next question
    next_answer = InterviewAnswer(
        session_id=session_id,
        step_number=next_step,
        agent_type=next_agent_type,
        question=result["content"],
        answer="",
        tokens_used=result["tokens_used"],
        latency_ms=result["latency_ms"],
        model_used=result.get("model", "unknown"),
    )
    db.add(next_answer)
    db.commit()

    return {
        "status": "ongoing",
        "next_question": result["content"],
        "step": next_step,
        "total_steps": session.total_steps,
        "agent_type": next_agent_type.value,
    }


def generate_report(session_id: str, db: Session) -> dict:
    """
    Generate the final performance report using the multi-agent crew.
    """
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id
    ).first()

    if not session:
        raise ValueError("Session not found")

    if session.status != InterviewStatus.COMPLETED:
        raise ValueError("Interview not yet completed")

    # Check for existing report
    existing_report = db.query(InterviewReport).filter(
        InterviewReport.session_id == session_id
    ).first()

    if existing_report:
        return _format_report_response(session, existing_report)

    # Gather all answers
    answers = db.query(InterviewAnswer).filter(
        InterviewAnswer.session_id == session_id
    ).order_by(InterviewAnswer.step_number).all()

    session_data = "\n".join([
        f"Step {a.step_number} ({a.agent_type.value if hasattr(a.agent_type, 'value') else a.agent_type}):\n"
        f"  Question: {a.question or 'N/A'}\n"
        f"  Answer: {a.answer or 'No answer provided'}"
        for a in answers
    ])

    # Try CrewAI first, fall back to direct LLM
    start_time = time.perf_counter()
    try:
        report_text = _generate_with_crew(session.role, session.experience, session_data)
    except Exception as e:
        logger.warning("crew_fallback_to_direct", error=str(e))
        report_text = _generate_with_direct_llm(session.role, session.experience, session_data, session_id)

    elapsed_ms = (time.perf_counter() - start_time) * 1000

    # Extract score
    import re
    score_match = re.search(r"(\d+)\s*/\s*100", report_text)
    overall_score = int(score_match.group(1)) if score_match else None

    # Persist report
    report = InterviewReport(
        session_id=session_id,
        overall_score=overall_score,
        raw_report=report_text,
        latency_ms=round(elapsed_ms, 2),
    )
    db.add(report)
    db.commit()

    logger.info(
        "report_generated",
        session_id=session_id,
        score=overall_score,
        latency_ms=round(elapsed_ms, 2),
    )

    return _format_report_response(session, report)


# ── Private helpers ───────────────────────────────────────────────


def _get_agent_type(step: int) -> AgentType:
    """Map step number to agent type."""
    if step <= 2:
        return AgentType.HR
    elif step <= 4:
        return AgentType.TECHNICAL
    else:
        return AgentType.CODING


def _build_question_prompt(step: int, role: str, experience: str) -> str:
    """Build the appropriate prompt for a given step."""
    if step == 2:
        return HR_FOLLOWUP.render(role=role, experience=experience)
    elif step == 3:
        if role.lower() in ("devops engineer", "devops"):
            return TECHNICAL_DEVOPS.render(
                experience=experience,
                focus_area="Docker and Kubernetes orchestration",
            )
        return TECHNICAL_QUESTION.render(
            role=role, experience=experience, question_number=1,
        )
    elif step == 4:
        if role.lower() in ("devops engineer", "devops"):
            return TECHNICAL_DEVOPS.render(
                experience=experience,
                focus_area="CI/CD pipelines and cloud infrastructure",
            )
        return TECHNICAL_QUESTION.render(
            role=role, experience=experience, question_number=2,
        )
    else:
        return CODING_CHALLENGE.render(role=role, experience=experience)


def _generate_with_crew(role: str, experience: str, session_data: str) -> str:
    """Generate report using CrewAI multi-agent system."""
    from ..crew_agents import generate_crew_report
    result = generate_crew_report(role, experience, session_data)
    return str(result)


def _generate_with_direct_llm(
    role: str, experience: str, session_data: str, session_id: str
) -> str:
    """
    Fallback: generate report directly via LLM (no CrewAI).
    Combines all three evaluation prompts into one call.
    """
    from ..prompts import EVALUATION, FEEDBACK_COACH, CAREER_ROADMAP

    combined_prompt = (
        f"{EVALUATION.render(role=role, experience=experience, session_data=session_data)}\n\n"
        f"---\n\n"
        f"After the evaluation, also provide:\n\n"
        f"{FEEDBACK_COACH.render(role=role, experience=experience, evaluation_summary='See evaluation above')}\n\n"
        f"---\n\n"
        f"{CAREER_ROADMAP.render(role=role, experience=experience, performance_summary='See evaluation above')}"
    )

    result = call_llm(
        combined_prompt,
        session_id=session_id,
        use_cache=False,
        context="evaluation",
    )
    return result["content"]


def _format_report_response(session: InterviewSession, report: InterviewReport) -> dict:
    """Format the report into the API response structure."""
    return {
        "session_id": session.id,
        "role": session.role,
        "experience": session.experience,
        "overall_score": report.overall_score,
        "report": report.raw_report or "",
        "tokens_used": report.tokens_used or 0,
        "latency_ms": report.latency_ms or 0.0,
    }
