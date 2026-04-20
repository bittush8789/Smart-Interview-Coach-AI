"""
Token and cost tracking for LLM usage.
Provides per-session and aggregate metrics.
"""

import time
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from collections import defaultdict
import structlog

logger = structlog.get_logger(__name__)

# Approximate cost per 1K tokens (input + output avg) in USD
COST_PER_1K_TOKENS = {
    "groq": 0.0002,       # Groq is very cheap
    "google": 0.001,      # Gemini Flash
    "openai": 0.005,      # GPT-4o-mini
}


@dataclass
class InvocationRecord:
    """Single LLM invocation record."""
    provider: str
    model: str
    tokens_used: int
    latency_ms: float
    timestamp: float = field(default_factory=time.time)
    session_id: Optional[str] = None
    step: Optional[int] = None
    success: bool = True
    error: Optional[str] = None


class TokenTracker:
    """
    Thread-safe token and cost tracker.
    Aggregates usage per session and globally for monitoring.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._records: List[InvocationRecord] = []
        self._session_totals: Dict[str, Dict] = defaultdict(
            lambda: {"tokens": 0, "cost_usd": 0.0, "latency_ms": 0.0, "calls": 0}
        )
        self._global_totals = {"tokens": 0, "cost_usd": 0.0, "calls": 0}

    def record(self, record: InvocationRecord):
        """Record an LLM invocation."""
        cost = (record.tokens_used / 1000) * COST_PER_1K_TOKENS.get(record.provider, 0.001)

        with self._lock:
            self._records.append(record)

            # Update session totals
            if record.session_id:
                s = self._session_totals[record.session_id]
                s["tokens"] += record.tokens_used
                s["cost_usd"] += cost
                s["latency_ms"] += record.latency_ms
                s["calls"] += 1

            # Update global totals
            self._global_totals["tokens"] += record.tokens_used
            self._global_totals["cost_usd"] += cost
            self._global_totals["calls"] += 1

        logger.info(
            "token_usage_recorded",
            provider=record.provider,
            tokens=record.tokens_used,
            cost_usd=round(cost, 6),
            latency_ms=record.latency_ms,
            session_id=record.session_id,
        )

    def get_session_usage(self, session_id: str) -> Dict:
        """Get aggregated usage for a specific session."""
        with self._lock:
            data = self._session_totals.get(session_id, {})
            return {
                "tokens": data.get("tokens", 0),
                "cost_usd": round(data.get("cost_usd", 0.0), 6),
                "latency_ms": round(data.get("latency_ms", 0.0), 2),
                "calls": data.get("calls", 0),
            }

    def get_global_usage(self) -> Dict:
        """Get aggregated global usage stats."""
        with self._lock:
            return {
                "total_tokens": self._global_totals["tokens"],
                "total_cost_usd": round(self._global_totals["cost_usd"], 6),
                "total_calls": self._global_totals["calls"],
                "active_sessions": len(self._session_totals),
            }

    def get_recent_records(self, limit: int = 50) -> List[Dict]:
        """Get recent invocation records for monitoring."""
        with self._lock:
            recent = self._records[-limit:]
            return [
                {
                    "provider": r.provider,
                    "model": r.model,
                    "tokens": r.tokens_used,
                    "latency_ms": r.latency_ms,
                    "session_id": r.session_id,
                    "success": r.success,
                    "timestamp": r.timestamp,
                }
                for r in reversed(recent)
            ]


# Global singleton
token_tracker = TokenTracker()
