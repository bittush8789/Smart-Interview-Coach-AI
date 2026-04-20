# Deployment Guide

## Local Development

```bash
# 1. Clone and setup
git clone <repo-url>
cd smart-interview-coach
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure
cp .env.example .env
# Edit .env with your API keys

# 4. Run
uvicorn backend.main:app --reload --port 8000
```

## Docker Deployment

```bash
# Build & run
docker compose up --build -d

# Verify health
curl http://localhost:8000/api/health

# View logs
docker compose logs -f app

# Stop
docker compose down
```

## Production Deployment Checklist

- [ ] Set `ENVIRONMENT=production` in .env
- [ ] Set a strong random `SECRET_KEY`
- [ ] Configure `ALLOWED_ORIGINS` to your domain
- [ ] Set up SSL certificates in `nginx/ssl/`
- [ ] Set real API keys for at least one LLM provider
- [ ] Configure proper `DATABASE_URL` (PostgreSQL recommended)
- [ ] Enable monitoring with `docker compose --profile monitoring up`
- [ ] Set up log aggregation (ELK/Datadog/CloudWatch)
- [ ] Configure backup strategy for database
- [ ] Set up alerting on `/api/health` endpoint
- [ ] Review rate limiting settings for your traffic

## Kubernetes Deployment

```bash
# Create namespace and deploy all resources
kubectl apply -f k8s/deployment.yaml

# Update secrets with real values (base64 encoded)
kubectl -n smart-interview edit secret app-secrets

# Verify deployment
kubectl -n smart-interview get pods -w
kubectl -n smart-interview get hpa

# Rolling update
kubectl -n smart-interview set image deployment/smart-interview-app \
    app=ghcr.io/your-org/smart-interview-coach:v2.0.1

# Rollback
kubectl -n smart-interview rollout undo deployment/smart-interview-app
```

## Backup Strategy

### SQLite (Development)
```bash
# Manual backup
cp data/smart_interview.db data/backup_$(date +%Y%m%d).db
```

### PostgreSQL (Production)
```bash
# Automated daily backup via cron
pg_dump -Fc smart_interview > backup_$(date +%Y%m%d).dump

# Restore
pg_restore -d smart_interview backup_20260420.dump
```

## Scaling Guide

| Users | Recommended Setup |
|-------|------------------|
| 1-50 | Single Docker container, SQLite |
| 50-500 | Docker Compose (app + nginx), PostgreSQL |
| 500-5000 | Kubernetes with HPA (2-5 pods), PostgreSQL |
| 5000+ | Kubernetes (5-10 pods), PostgreSQL cluster, Redis cache |
