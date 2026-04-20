<div align="center">

# 🤖 Smart Interview Coach AI

### Production-Ready AI Interview Preparation Platform

[![CI/CD](https://github.com/your-org/smart-interview-coach/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/your-org/smart-interview-coach/actions)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](Dockerfile)

*Practice for your dream role with a multi-agent AI system — get scored feedback, coaching tips, and a personalized career roadmap.*

</div>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Multi-Agent Interview** | 5-round interview with Host, HR, Technical, and Coding AI agents |
| **Role-Specific Questions** | Tailored for DevOps, Python, Frontend, Backend, Data, ML, Cloud roles |
| **AI Evaluation Crew** | CrewAI-powered scoring (Performance Evaluator + Coach + Career Guide) |
| **LLM Fallback System** | Automatic Groq → Google Gemini → OpenAI failover |
| **Token & Cost Tracking** | Real-time usage monitoring with per-session and global metrics |
| **Response Guardrails** | Hallucination detection, PII blocking, prompt injection filtering |
| **LLM Response Caching** | LRU cache with TTL to reduce costs and latency |
| **Versioned Prompts** | All prompts are versioned, templated, and auditable |
| **Production Security** | OWASP headers, rate limiting, input sanitization, CORS hardening |
| **Observability** | Structured JSON logging, Prometheus metrics, request tracing |
| **Kubernetes Ready** | Full K8s manifests with HPA, Ingress, ConfigMap, Secrets |

---

## 🏗️ Architecture

```mermaid
graph TD
    subgraph Client
        UI["Frontend SPA<br/>HTML/CSS/JS"]
    end

    subgraph Nginx["Nginx Reverse Proxy"]
        SSL["SSL Termination"]
        RL["Rate Limiting"]
        GZIP["Gzip Compression"]
    end

    subgraph FastAPI["FastAPI Application"]
        MW["Middleware Stack<br/>Security | Logging | CORS"]
        RT["API Routes<br/>/start-interview | /submit-answer | /report"]
        SVC["Service Layer<br/>Interview Service"]

        subgraph LLMOps["LLMOps Engine"]
            FB["Multi-Provider Fallback<br/>Groq → Gemini → OpenAI"]
            GR["Guardrails<br/>Hallucination | PII | Injection"]
            CA["LRU Cache<br/>TTL-based"]
            TT["Token Tracker<br/>Cost Monitoring"]
        end

        subgraph Agents["CrewAI Evaluation"]
            EV["Performance Evaluator"]
            CO["Interview Coach"]
            CG["Career Counselor"]
        end
    end

    subgraph Storage
        DB[("SQLite / PostgreSQL")]
    end

    subgraph Monitoring
        PROM["Prometheus"]
        LOG["Structured Logs<br/>JSON → ELK/Datadog"]
    end

    UI --> SSL --> RT
    RT --> MW --> SVC
    SVC --> FB --> GR --> CA --> TT
    SVC --> Agents
    Agents --> FB
    SVC --> DB
    MW --> LOG
    FastAPI --> PROM
```

---

## 📂 Project Structure

```
smart-Ai/
├── backend/                    # FastAPI application
│   ├── __init__.py
│   ├── main.py                 # App entry point, middleware, lifecycle
│   ├── config.py               # Pydantic settings with validation
│   ├── db.py                   # SQLAlchemy engine, session, WAL mode
│   ├── models.py               # ORM models with relationships & indexes
│   ├── schemas.py              # Request/response schemas + sanitization
│   ├── routes.py               # API endpoints with rate limiting
│   ├── prompts.py              # Versioned prompt templates + registry
│   ├── crew_agents.py          # CrewAI evaluation crew (3 agents)
│   ├── langchain_utils.py      # Backward-compat LLM wrapper
│   ├── middleware/
│   │   ├── security.py         # OWASP headers, request ID, tracing
│   │   ├── rate_limiter.py     # SlowAPI rate limiting
│   │   └── logging_config.py   # Structured logging (JSON/console)
│   ├── llmops/
│   │   ├── fallback.py         # Multi-provider fallback + retry
│   │   ├── token_tracker.py    # Usage & cost monitoring
│   │   ├── cache.py            # LRU cache with TTL
│   │   └── guardrails.py       # Output validation + safety
│   └── services/
│       ├── __init__.py         # Unified LLM service (call_llm)
│       └── interview_service.py # Interview business logic
├── frontend/                   # Static SPA
│   ├── index.html              # Semantic HTML with SEO
│   ├── style.css               # Design system (glassmorphism)
│   └── script.js               # API client with XSS prevention
├── tests/                      # Pytest test suite
├── k8s/                        # Kubernetes manifests
│   └── deployment.yaml         # NS, Deploy, SVC, Ingress, HPA
├── nginx/                      # Reverse proxy config
├── monitoring/                 # Prometheus config
├── .github/workflows/          # CI/CD pipeline
│   └── ci-cd.yml               # Lint → Test → Scan → Build → Deploy
├── Dockerfile                  # Multi-stage production build
├── docker-compose.yml          # App + Nginx + Prometheus
├── requirements.txt            # Production dependencies
├── requirements-dev.txt        # Dev/test dependencies
├── .env.example                # Environment variable template
├── .gitignore
└── .dockerignore
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- At least one LLM API key: [Groq](https://console.groq.com/) (free) | [Google AI](https://aistudio.google.com/) | [OpenAI](https://platform.openai.com/)

### 1. Clone & Setup
```bash
git clone https://github.com/your-org/smart-interview-coach.git
cd smart-interview-coach

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env — set at least GROQ_API_KEY
```

### 3. Run
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** — the frontend is served automatically.

### 4. API Docs
Visit **http://localhost:8000/docs** for interactive Swagger UI.

---

## 🐳 Docker Deployment

```bash
# Build and run
docker compose up --build -d

# With monitoring (Prometheus)
docker compose --profile monitoring up --build -d

# Check health
curl http://localhost:8000/api/health
```

---

## ☸️ Kubernetes Deployment

```bash
# Apply all manifests
kubectl apply -f k8s/deployment.yaml

# Verify
kubectl -n smart-interview get pods,svc,hpa

# Check logs
kubectl -n smart-interview logs -l app=smart-interview-coach -f
```

---

## 🔒 Security Features

| Layer | Implementation |
|-------|----------------|
| **Headers** | HSTS, X-Frame-Options DENY, X-Content-Type-Options, XSS Protection |
| **Rate Limiting** | Per-endpoint limits (10-30/min for LLM routes) |
| **Input Validation** | Pydantic schemas with HTML stripping, length limits, UUID validation |
| **XSS Prevention** | Server-side sanitization + client-side `textContent` rendering |
| **Prompt Injection** | Pattern-based filtering of known injection techniques |
| **CORS** | Restricted origins (no wildcard in production) |
| **Secrets** | Environment variables only, never hardcoded |
| **Container** | Non-root user, multi-stage build, minimal base image |
| **CI/CD** | Bandit SAST + Safety dependency scan + Trivy container scan |

---

## 📊 API Endpoints

| Method | Endpoint | Description | Rate Limit |
|--------|----------|-------------|------------|
| `GET` | `/api/health` | Health check | None |
| `GET` | `/api/metrics` | LLM usage + cache stats | None |
| `GET` | `/api/prompts` | List prompt versions | None |
| `POST` | `/api/start-interview` | Begin session | 10/min |
| `POST` | `/api/submit-answer` | Submit answer | 20/min |
| `GET` | `/api/report/{id}` | Get evaluation report | 5/min |
| `GET` | `/prometheus` | Prometheus metrics | Internal |

---

## 🧠 LLMOps Architecture

```
Request → Sanitize Prompt → Check Cache → Invoke LLM (with Fallback)
                                              ↓
                                    Groq (Primary)
                                    Google Gemini (Fallback 1)
                                    OpenAI (Fallback 2)
                                              ↓
                              Validate Response (Guardrails)
                                              ↓
                              Track Tokens & Cost → Cache Result → Return
```

**Key capabilities:**
- **Fallback chain**: Groq → Gemini → OpenAI with exponential backoff retry
- **Caching**: SHA-256 keyed LRU cache with configurable TTL
- **Guardrails**: Hallucination patterns, PII detection, relevance scoring
- **Tracking**: Per-session and global token/cost/latency metrics
- **Prompt versioning**: All prompts are named, versioned, and registered

---

## 🛠️ Tech Stack

| Category | Technology |
|----------|------------|
| **Backend** | Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2 |
| **AI/LLM** | LangChain, CrewAI, Groq/Gemini/OpenAI |
| **Frontend** | HTML5, CSS3, Vanilla JS (Glassmorphism UI) |
| **Database** | SQLite (dev) / PostgreSQL (prod) |
| **DevOps** | Docker, Docker Compose, Nginx, Kubernetes |
| **CI/CD** | GitHub Actions (lint → test → scan → build → deploy) |
| **Security** | SlowAPI, Bandit, Trivy, OWASP headers |
| **Observability** | structlog, Prometheus, request tracing |

---

## 📈 Monitoring

- **`/api/health`** — Load balancer health check
- **`/api/metrics`** — LLM usage, cache hit rates, recent invocations
- **`/prometheus`** — Prometheus-compatible metrics endpoint
- **Structured logs** — JSON format in production for ELK/Datadog/CloudWatch

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/amazing`)
3. Install dev dependencies (`pip install -r requirements-dev.txt`)
4. Run tests (`pytest tests/ -v`)
5. Run linter (`ruff check backend/`)
6. Submit a PR

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
<strong>Built with ❤️ for developers who want to ace their next interview</strong>
</div>
