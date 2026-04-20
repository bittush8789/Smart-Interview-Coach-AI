from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .db import get_db, InterviewSession, InterviewAnswer
from .crew_agents import create_interview_agents, generate_report
from .langchain_utils import get_llm
import uuid
import json

router = APIRouter()

ROLES_QUESTIONS = {
    "HR": "Tell me about yourself and why you are interested in this role.",
    "Technical": "Can you explain the most challenging project you've worked on recently?",
    "Coding": "Write a function to check if a string is a palindrome. Explain your logic.",
    "Special": "Explain the core components of a CI/CD pipeline and how you've used them."
}

@router.post("/start-interview")
async def start_interview(role: str, experience: str, db: Session = Depends(get_db)):
    session_id = str(uuid.uuid4())
    new_session = InterviewSession(
        id=session_id,
        role=role,
        experience=experience,
        current_step=1,
        total_steps=5,
        status="started"
    )
    db.add(new_session)
    db.commit()
    
    # First question is always Host/HR intro
    llm = get_llm()
    prompt = f"As an Interview Host, welcome the candidate for the {role} position ({experience} level) and ask the first HR question: 'Tell me about yourself and your background.'"
    question = llm.invoke(prompt).content
    
    return {"session_id": session_id, "question": question, "step": 1}

@router.post("/submit-answer")
async def submit_answer(session_id: str, answer: str, db: Session = Depends(get_db)):
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Determine step and agent type
    step = session.current_step
    agent_type = "HR" if step <= 2 else ("Technical" if step <= 4 else "Coding")
    
    # Store the answer (we'd normally store the question too, but for simplicity we'll assume we know it or get it from previous call)
    # In a real app, we'd pass the question from the frontend or store it in DB.
    # Let's assume the frontend sends the question too for better tracking.
    
    # For now, just store answer.
    new_answer = InterviewAnswer(
        session_id=session_id,
        answer=answer,
        agent_type=agent_type
    )
    db.add(new_answer)
    
    session.current_step += 1
    db.commit()
    
    if session.current_step > session.total_steps:
        session.status = "completed"
        db.commit()
        return {"status": "completed", "message": "Interview finished"}
    
    # Generate next question based on new step
    llm = get_llm()
    if session.current_step == 2:
        prompt = f"As an HR Agent, ask another behavioral question for a {session.role} role."
    elif session.current_step == 3:
        if session.role == "DevOps Engineer":
            prompt = "As a Senior DevOps Engineer, ask a technical question specifically about Docker or Kubernetes and their orchestration."
        else:
            prompt = f"As a Technical Lead, ask a core technical question about {session.role} for {session.experience} level."
    elif session.current_step == 4:
        if session.role == "DevOps Engineer":
            prompt = "As a Senior DevOps Engineer, ask a technical question about CI/CD pipelines using Jenkins or cloud infrastructure on AWS/Terraform."
        else:
            prompt = f"As a Technical Lead, ask another advanced technical question about {session.role}."
    else:
        prompt = f"As a Coding Agent, provide a short coding or logic puzzle for a {session.role} candidate."
        
    next_question = llm.invoke(prompt).content
    return {"status": "ongoing", "next_question": next_question, "step": session.current_step}

@router.get("/report/{session_id}")
async def get_report(session_id: str, db: Session = Depends(get_db)):
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session or session.status != "completed":
        raise HTTPException(status_code=404, detail="Session not found or not completed")
    
    answers = db.query(InterviewAnswer).filter(InterviewAnswer.session_id == session_id).all()
    session_data = "\n".join([f"Agent {a.agent_type}: {a.answer}" for a in answers])
    
    report = generate_report(session.role, session.experience, session_data)
    
    # In a real app, we'd parse the crew output better. CrewAI output is often a string.
    return {"report": str(report)}
