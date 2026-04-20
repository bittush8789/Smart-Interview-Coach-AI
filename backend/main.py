"""
Smart Interview Coach AI — FastAPI Application Entry Point.

Production-ready setup with:
- Structured logging
- Security middleware (headers, CORS)
- Rate limiting
- Prometheus metrics
- Graceful startup/shutdown lifecycle
- Static file serving for the frontend
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
import structlog
import os

from .config import settings
from .db import init_db
from .routes import router as api_router
from .middleware.security import SecurityHeadersMiddleware
from .middleware.rate_limiter import limiter
from .middleware.logging_config import setup_logging


# ── Structured Logging (must be first) ────────────────────────────
setup_logging()
logger = structlog.get_logger(__name__)


# ── Application Lifecycle ─────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle hooks."""
    # ── Startup ───────────────────────────────────────────────────
    logger.info(
        "application_starting",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        provider=settings.PRIMARY_PROVIDER,
    )
    init_db()
    logger.info("application_ready")

    yield

    # ── Shutdown ──────────────────────────────────────────────────
    logger.info("application_shutting_down")


# ── FastAPI App ───────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-powered interview preparation platform with multi-agent evaluation. "
        "Practice with HR, Technical, and Coding agents — get detailed feedback "
        "and a personalized career roadmap."
    ),
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)


# ── Rate Limiter ──────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# ── Middleware Stack (order matters — outermost first) ────────────

# 1. Security headers + request ID + logging
app.add_middleware(SecurityHeadersMiddleware)

# 2. CORS — restrict origins in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)


# ── Prometheus Metrics ────────────────────────────────────────────
if settings.ENABLE_METRICS:
    try:
        from prometheus_fastapi_instrumentator import Instrumentator
        Instrumentator().instrument(app).expose(app, endpoint="/prometheus")
        logger.info("prometheus_metrics_enabled")
    except ImportError:
        logger.warning("prometheus_package_not_installed")


# ── API Routes ────────────────────────────────────────────────────
app.include_router(api_router, prefix=settings.API_PREFIX)


# ── Static Frontend Serving ───────────────────────────────────────
# Serve the frontend from the project root
_frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
_root_dir = os.path.dirname(os.path.dirname(__file__))

# Determine frontend path (check both /frontend and root)
if os.path.isdir(_frontend_dir):
    _static_dir = _frontend_dir
elif os.path.isfile(os.path.join(_root_dir, "index.html")):
    _static_dir = _root_dir
else:
    _static_dir = None


@app.get("/", include_in_schema=False)
async def serve_frontend():
    """Serve the frontend SPA."""
    if _static_dir:
        index_path = os.path.join(_static_dir, "index.html")
        if os.path.isfile(index_path):
            return FileResponse(index_path)
    return {"message": f"{settings.APP_NAME} API v{settings.APP_VERSION} is running"}


if _static_dir:
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")


# ── Module-level runner for development ───────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
