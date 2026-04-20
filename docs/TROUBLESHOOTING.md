# Troubleshooting Guide

## Common Issues

### 1. "All LLM providers failed"
**Cause:** No valid API keys configured.
**Fix:**
```bash
# Verify .env has at least one key
cat .env | grep API_KEY

# Test Groq key directly
curl -H "Authorization: Bearer $GROQ_API_KEY" \
     https://api.groq.com/openai/v1/models
```

### 2. Backend starts but no questions generated
**Cause:** API key is set but invalid or rate-limited.
**Fix:** Check the structured logs for `llm_invocation_retry` entries:
```bash
docker compose logs app | grep "provider_unavailable"
```

### 3. Frontend shows "Failed to start interview"
**Cause:** CORS or network issue.
**Fix:**
- Ensure backend is running on port 8000
- Check browser console for CORS errors
- Verify `ALLOWED_ORIGINS` in `.env` includes your frontend URL

### 4. Database locked (SQLite)
**Cause:** Multiple concurrent writes to SQLite.
**Fix:** The app uses WAL mode by default. If still occurring:
```bash
# Restart the app to release locks
docker compose restart app

# For production, switch to PostgreSQL:
DATABASE_URL=postgresql://user:pass@host:5432/dbname
```

### 5. Docker build fails on `crewai`
**Cause:** CrewAI has complex native dependencies.
**Fix:**
```bash
# Ensure build-essential is in Dockerfile (already included)
docker compose build --no-cache app
```

### 6. Rate limit errors (429)
**Cause:** Exceeding configured request limits.
**Fix:**
```bash
# Increase limit in .env
RATE_LIMIT_PER_MINUTE=60
```

### 7. High latency on report generation
**Cause:** CrewAI runs 3 sequential agents — each makes an LLM call.
**Fix:**
- Enable caching: `ENABLE_LLM_CACHE=true`
- Use a faster model: `GROQ_MODEL=llama-3.1-8b-instant`
- If CrewAI is too slow, the app auto-falls back to direct LLM

## Diagnostic Commands

```bash
# Health check
curl http://localhost:8000/api/health

# View LLM usage metrics
curl http://localhost:8000/api/metrics

# Check prompt versions
curl http://localhost:8000/api/prompts

# Docker container status
docker compose ps
docker compose logs --tail=50 app

# Kubernetes diagnostics
kubectl -n smart-interview describe pod <pod-name>
kubectl -n smart-interview logs <pod-name> --tail=100
```

## Getting Help
1. Check structured logs first (`docker compose logs app`)
2. Review `/api/metrics` for LLM failure patterns
3. Open an issue with: error message + logs + environment details
