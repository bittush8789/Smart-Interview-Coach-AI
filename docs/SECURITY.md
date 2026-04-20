# Security Guide

## Security Architecture

Smart Interview Coach AI implements defense-in-depth security across all layers.

## Application Security

### Input Validation & Sanitization
- All API inputs validated via **Pydantic v2** schemas
- HTML tags stripped from all user inputs
- Special characters escaped to prevent XSS
- UUID format validation for session IDs
- Maximum input length enforcement (5000 chars)

### Output Security
- Frontend uses `textContent` instead of `innerHTML` (XSS-safe)
- LLM responses validated through guardrails before display
- PII patterns detected and blocked in AI responses

### Prompt Injection Prevention
- Known injection patterns filtered before sending to LLM
- Patterns include: "ignore previous instructions", "you are now", etc.
- All filtered attempts are logged for monitoring

### Rate Limiting
| Endpoint | Limit |
|----------|-------|
| `POST /api/start-interview` | 10 requests/minute |
| `POST /api/submit-answer` | 20 requests/minute |
| `GET /api/report/{id}` | 5 requests/minute |

### CORS Policy
- Development: localhost origins only
- Production: specific domain whitelist (no wildcards)
- Credentials restricted to specific methods (GET, POST)

## Network Security

### HTTPS / SSL
- Nginx terminates SSL with TLS 1.2+ only
- HSTS header with 1-year max-age
- HTTP → HTTPS redirect enforced

### Security Headers (OWASP)
```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Strict-Transport-Security: max-age=31536000; includeSubDomains
```

## Container Security
- **Non-root user** in Docker container
- **Multi-stage build** minimizes attack surface
- **Trivy scan** in CI/CD for CVEs
- **Read-only volumes** for config files

## Secrets Management
- All secrets via environment variables
- `.env` file excluded from git
- Kubernetes Secrets for production
- No hardcoded credentials in source code

## CI/CD Security Pipeline
1. **Ruff** — Code linting and formatting
2. **Bandit** — Static Application Security Testing (SAST)
3. **Safety** — Dependency vulnerability scanning
4. **Trivy** — Container image vulnerability scanning

## Vulnerability Remediation

If a vulnerability is found:
1. Check `bandit-report.json` artifact from CI/CD
2. Update affected dependency: `pip install --upgrade <package>`
3. Re-run security scan: `bandit -r backend/ && safety check`
4. If container CVE: rebuild with `docker compose build --no-cache`
