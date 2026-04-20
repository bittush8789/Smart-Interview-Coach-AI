"""
CrewAI multi-agent system for interview evaluation.
Uses versioned prompts and the production LLM service.
"""

import structlog
from crewai import Agent, Task, Crew, Process
from .services.llm_service import get_llm_for_crew
from .prompts import EVALUATION, FEEDBACK_COACH, CAREER_ROADMAP

logger = structlog.get_logger(__name__)


def _create_agents(role: str, experience: str):
    """
    Create the evaluation crew agents with the production LLM.
    Only creates agents needed for report generation (not interview flow).
    """
    llm, provider = get_llm_for_crew()

    logger.info("crew_agents_created", provider=provider, role=role)

    evaluator = Agent(
        role="Performance Evaluator",
        goal=f"Provide a detailed, objective evaluation of a {role} interview candidate.",
        backstory=(
            "You are a data-driven talent evaluator with 15 years of experience. "
            "You focus on technical accuracy, communication clarity, and practical depth. "
            "You score fairly and provide evidence-based assessments."
        ),
        verbose=False,
        allow_delegation=False,
        llm=llm,
    )

    coach = Agent(
        role="Interview Coach",
        goal="Provide actionable, encouraging feedback for candidate improvement.",
        backstory=(
            "You are a professional interview coach who has helped 1000+ candidates "
            "land their dream jobs. You balance honesty with encouragement and always "
            "provide specific, implementable advice."
        ),
        verbose=False,
        allow_delegation=False,
        llm=llm,
    )

    career_guide = Agent(
        role="Career Counselor",
        goal=f"Create a personalized growth roadmap for a {role} professional.",
        backstory=(
            "You are a career development strategist who tracks industry trends. "
            "You create realistic, structured learning paths tailored to each "
            "candidate's current level and target growth areas."
        ),
        verbose=False,
        allow_delegation=False,
        llm=llm,
    )

    return {
        "evaluator": evaluator,
        "coach": coach,
        "guide": career_guide,
    }


def generate_crew_report(role: str, experience: str, session_data: str) -> str:
    """
    Run the CrewAI evaluation pipeline.
    Sequential process: Evaluate → Coach → Roadmap.

    Returns the aggregated report as a string.
    """
    agents = _create_agents(role, experience)

    evaluation_task = Task(
        description=EVALUATION.render(
            role=role,
            experience=experience,
            session_data=session_data,
        ),
        agent=agents["evaluator"],
        expected_output=(
            "A detailed evaluation report with overall score out of 100, "
            "category scores, strengths, weaknesses, and hire recommendation."
        ),
    )

    feedback_task = Task(
        description=FEEDBACK_COACH.render(
            role=role,
            experience=experience,
            evaluation_summary="Based on the evaluation above",
        ),
        agent=agents["coach"],
        expected_output=(
            "Specific, actionable improvement tips with resource recommendations "
            "and example answers for weak areas."
        ),
    )

    roadmap_task = Task(
        description=CAREER_ROADMAP.render(
            role=role,
            experience=experience,
            performance_summary="Based on the evaluation and feedback above",
        ),
        agent=agents["guide"],
        expected_output=(
            "A structured 30-60-90 day learning roadmap with specific skills, "
            "resources, and project recommendations."
        ),
    )

    crew = Crew(
        agents=[agents["evaluator"], agents["coach"], agents["guide"]],
        tasks=[evaluation_task, feedback_task, roadmap_task],
        verbose=False,
        process=Process.sequential,
    )

    logger.info("crew_kickoff_started", role=role)

    try:
        result = crew.kickoff()
        logger.info("crew_kickoff_completed", role=role)
        return str(result)
    except Exception as e:
        logger.error("crew_kickoff_failed", error=str(e))
        raise
