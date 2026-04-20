# Smart Interview Coach AI 🤖

Smart Interview Coach AI is a professional, free-to-use platform designed to help candidates practice for their dream jobs using a multi-agent AI system powered by Gemini, LangChain, and CrewAI.

## 🚀 Features

- **Multi-Agent Flow**: Hosted, HR, Technical, and Coding agents manage your interview.
- **Role Specific**: Tailored questions for DevOps, Python, Frontend, Java, and Data Analyst roles.
- **Deep Evaluation**: Get a detailed report with scores, strengths, weaknesses, and a learning roadmap.
- **No Signup**: Practice instantly without any authentication or payment.
- **Modern UI**: Clean, responsive glassmorphism design.

## 🏗 Application Architecture

The application follows a modern decoupled architecture with a multi-agent AI orchestration layer.

### Architecture Diagram

```mermaid
graph TD
    subgraph Frontend
        UI[Web UI - HTML/CSS/JS]
    end

    subgraph Backend [FastAPI Server]
        API[API Endpoints - Routes]
        DB_Layer[SQLAlchemy ORM]
        Agent_Layer[CrewAI Multi-Agent System]
        LLM_Layer[LangChain + Gemini API]
    end

    subgraph Storage
        DB[(SQLite Database)]
    end

    UI <--> API
    API <--> DB_Layer
    DB_Layer <--> DB
    API <--> Agent_Layer
    Agent_Layer <--> LLM_Layer
    API <--> LLM_Layer
```

### Technical Workflow

1.  **Session Initiation**: When a candidate starts an interview, a unique session is created in the **SQLite** database. The **Interview Host** agent (via LangChain + Gemini) generates a personalized welcome message and the first HR question.
2.  **Interview Progress**:
    - **Step 1-2 (HR)**: Behavioral assessment focusing on cultural fit and soft skills.
    - **Step 3-4 (Technical)**: Role-specific technical deep-dive (e.g., Docker/K8s for DevOps).
    - **Step 5 (Coding)**: Logic and coding challenges.
3.  **Answer Processing**: Every answer is captured and persisted in the database, allowing for stateful conversation management across the stateless FastAPI endpoints.
4.  **Multi-Agent Evaluation**: Once complete, the **CrewAI** engine triggers a sequential process:
    - **Performance Evaluator**: Scores the overall interview and identifies technical gaps.
    - **Interview Coach**: Provides actionable feedback and behavioral tips.
    - **Career Counselor**: Suggests a 30-60-90 day learning roadmap.
5.  **Report Generation**: The final aggregated output from the agents is sent back to the frontend for a premium report display.

## 🛠 Tech Stack

- **Frontend**: HTML5, CSS3, Vanilla JavaScript (Glassmorphism UI)
- **Backend**: Python, FastAPI
- **AI Orchestration**: CrewAI (Multi-Agent System)
- **LLM Framework**: LangChain
- **Model**: Google Gemini Pro
- **Database**: SQLite with SQLAlchemy ORM
- **DevOps**: Docker

## 📋 Prerequisites

- Python 3.10+
- Google Gemini API Key ([Get it here](https://aistudio.google.com/))

## 🏃 Getting Started

### 1. Clone the repository
```bash
git clone <repository-url>
cd smart-interview-coach
```

### 2. Setup Backend
1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set your API Key:
   - Create a `.env` file and add your key:
     ```env
     GOOGLE_API_KEY=your_actual_api_key_here
     ```
4. Run the FastAPI server:
   ```bash
   python -m uvicorn backend.main:app --reload
   ```

### 3. Setup Frontend
Simply open `index.html` in your browser. Alternatively, use a Live Server for a better experience.

## 🐳 Running with Docker

1. Build the image:
   ```bash
   docker build -t smart-interview-coach .
   ```
2. Run the container:
   ```bash
   docker run -p 8000:8000 --env-file .env smart-interview-coach
   ```

## 📂 Project Structure

- `index.html`: Main UI with glassmorphism design.
- `style.css`: Modern responsive styling.
- `script.js`: Frontend logic and API integration.
- `backend/`: FastAPI application.
  - `main.py`: Entry point and CORS configuration.
  - `routes.py`: Interview flow and report endpoints.
  - `crew_agents.py`: AI Agent definitions and Task orchestration.
  - `langchain_utils.py`: Gemini model configuration.
  - `db.py`: Database models and session management.
  - `prompts.py`: System prompts for agents.
