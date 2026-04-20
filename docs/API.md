# API Documentation

## Base URL
- Development: `http://localhost:8000/api`
- Production: `https://your-domain.com/api`

## Authentication
Currently no authentication required (public API). For production, add API key or OAuth2.

---

## Endpoints

### `GET /api/health`
Health check for load balancers.

**Response:**
```json
{
    "status": "healthy",
    "version": "2.0.0",
    "environment": "production",
    "database": "connected",
    "llm_provider": "groq"
}
```

---

### `GET /api/metrics`
LLM usage and cache statistics.

**Response:**
```json
{
    "llm_usage": {
        "total_tokens": 15240,
        "total_cost_usd": 0.003048,
        "total_calls": 42,
        "active_sessions": 7
    },
    "cache": {
        "size": 23,
        "max_size": 500,
        "hits": 15,
        "misses": 27,
        "hit_rate": 0.3571,
        "ttl_seconds": 3600
    }
}
```

---

### `POST /api/start-interview`
Start a new interview session.

**Rate Limit:** 10/minute

**Request Body:**
```json
{
    "role": "DevOps Engineer",
    "experience": "Senior"
}
```

**Response (200):**
```json
{
    "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "question": "Welcome! Tell me about yourself...",
    "step": 1,
    "total_steps": 5,
    "agent_type": "host"
}
```

**Validation Rules:**
- `role`: 2-100 chars, HTML stripped
- `experience`: 2-50 chars, HTML stripped

---

### `POST /api/submit-answer`
Submit answer for current step.

**Rate Limit:** 20/minute

**Request Body:**
```json
{
    "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "answer": "I have 5 years of experience in..."
}
```

**Response (200) — Next question:**
```json
{
    "status": "ongoing",
    "next_question": "Can you explain...",
    "step": 2,
    "total_steps": 5,
    "agent_type": "hr"
}
```

**Response (200) — Interview complete:**
```json
{
    "status": "completed",
    "message": "Interview finished! Generating your performance report..."
}
```

---

### `GET /api/report/{session_id}`
Generate and retrieve the performance report.

**Rate Limit:** 5/minute

**Response (200):**
```json
{
    "session_id": "a1b2c3d4-...",
    "role": "DevOps Engineer",
    "experience": "Senior",
    "overall_score": 78,
    "report": "## Evaluation Report\n\n**Overall Score: 78/100**\n...",
    "tokens_used": 3240,
    "latency_ms": 8520.5
}
```

---

## Error Responses

All errors follow this format:
```json
{
    "detail": "Human-readable error message"
}
```

| Status Code | Meaning |
|-------------|---------|
| 400 | Bad request / validation error |
| 404 | Session not found |
| 422 | Validation error (Pydantic) |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
