from crewai import Agent, Task, Crew, Process
from .langchain_utils import get_llm
from .prompts import *

def create_interview_agents(role, experience):
    llm = get_llm()

    host = Agent(
        role='Interview Host',
        goal=f'Manage the interview flow for a {role} position.',
        backstory='You are a professional recruiter with 10 years of experience in talent acquisition.',
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    hr_agent = Agent(
        role='HR Manager',
        goal='Assess cultural fit and behavioral traits.',
        backstory='You are an empathetic HR manager focused on finding the right cultural fit.',
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    tech_agent = Agent(
        role='Technical Lead',
        goal=f'Evaluate technical depth in {role}.',
        backstory=f'You are a senior technical lead with deep expertise in {role} and {experience} experience level.',
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    coding_agent = Agent(
        role='Senior Developer',
        goal='Evaluate coding and problem-solving skills.',
        backstory='You love clean code and efficient algorithms.',
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    evaluator = Agent(
        role='Performance Evaluator',
        goal='Provide a detailed score and analysis of the interview.',
        backstory='You are data-driven and objective, focusing on correctness and communication.',
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    coach = Agent(
        role='Interview Coach',
        goal='Provide actionable feedback for improvement.',
        backstory='You help candidates reach their full potential by identifying growth areas.',
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    career_guide = Agent(
        role='Career Counselor',
        goal='Suggest a future roadmap based on the interview.',
        backstory='You help developers plan their career paths and skill acquisitions.',
        verbose=True,
        allow_delegation=False,
        llm=llm
    )

    return {
        "host": host,
        "hr": hr_agent,
        "tech": tech_agent,
        "coding": coding_agent,
        "evaluator": evaluator,
        "coach": coach,
        "guide": career_guide
    }

def generate_report(role, experience, session_data):
    agents = create_interview_agents(role, experience)
    
    evaluation_task = Task(
        description=f"Evaluate the following interview session for a {role} role with {experience} level. Session data: {session_data}. Provide a score out of 100, strengths, and weaknesses.",
        agent=agents['evaluator'],
        expected_output="A detailed evaluation report with score, strengths, and weaknesses."
    )

    feedback_task = Task(
        description="Based on the evaluation, provide specific feedback and tips for improvement.",
        agent=agents['coach'],
        expected_output="A set of actionable tips for the candidate."
    )

    roadmap_task = Task(
        description=f"Provide a learning roadmap for the candidate to excel in the {role} role.",
        agent=agents['guide'],
        expected_output="A structured learning roadmap with recommended skills."
    )

    crew = Crew(
        agents=[agents['evaluator'], agents['coach'], agents['guide']],
        tasks=[evaluation_task, feedback_task, roadmap_task],
        verbose=True,
        process=Process.sequential
    )

    return crew.kickoff()
