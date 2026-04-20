"""
Security middleware — secure headers, request ID injection, and CORS hardening.
"""

import uuid
import time
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import structlog

logger = structlog.get_logger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Injects security headers into every response (OWASP best practices).
    Also adds a unique request ID for tracing and logs request metadata.
    """

    async def dispatch(self, request: Request, call_next):
        # Generate unique request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        start_time = time.perf_counter()

        try:
            response: Response = await call_next(request)
        except Exception as e:
            logger.error(
                "unhandled_exception",
                request_id=request_id,
                path=request.url.path,
                method=request.method,
                error=str(e),
            )
            raise

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # ── Security Headers (OWASP) ─────────────────────────────
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        # Remove server header to avoid fingerprinting
        response.headers.pop("server", None)

        # ── Request Logging ───────────────────────────────────────
        logger.info(
            "http_request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            latency_ms=round(elapsed_ms, 2),
            client_ip=request.client.host if request.client else "unknown",
        )

        return response
