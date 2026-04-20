"""
In-memory LRU cache for LLM responses.
Reduces redundant API calls and latency for repeated/similar prompts.
"""

import hashlib
import time
import threading
from collections import OrderedDict
from typing import Optional, Dict
import structlog

from ..config import settings

logger = structlog.get_logger(__name__)


class LLMCache:
    """
    Thread-safe LRU cache with TTL for LLM responses.
    Keys are SHA-256 hashes of (prompt + provider + temperature).
    """

    def __init__(
        self,
        max_size: int = None,
        ttl_seconds: int = None,
    ):
        self._max_size = max_size or settings.CACHE_MAX_SIZE
        self._ttl = ttl_seconds or settings.CACHE_TTL_SECONDS
        self._cache: OrderedDict[str, Dict] = OrderedDict()
        self._lock = threading.Lock()
        self._hits = 0
        self._misses = 0

    @staticmethod
    def _make_key(prompt: str, provider: str, temperature: float) -> str:
        """Create a deterministic cache key."""
        raw = f"{prompt}|{provider}|{temperature}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, prompt: str, provider: str, temperature: float) -> Optional[Dict]:
        """Retrieve a cached response if it exists and hasn't expired."""
        if not settings.ENABLE_LLM_CACHE:
            return None

        key = self._make_key(prompt, provider, temperature)

        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                # Check TTL
                if time.time() - entry["cached_at"] < self._ttl:
                    # Move to end (most recently used)
                    self._cache.move_to_end(key)
                    self._hits += 1
                    logger.debug("cache_hit", key=key[:12])
                    return entry["data"]
                else:
                    # Expired — remove
                    del self._cache[key]

            self._misses += 1
            return None

    def set(self, prompt: str, provider: str, temperature: float, data: Dict):
        """Store a response in the cache."""
        if not settings.ENABLE_LLM_CACHE:
            return

        key = self._make_key(prompt, provider, temperature)

        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                self._cache[key] = {"data": data, "cached_at": time.time()}
            else:
                self._cache[key] = {"data": data, "cached_at": time.time()}
                # Evict oldest if over capacity
                if len(self._cache) > self._max_size:
                    evicted_key, _ = self._cache.popitem(last=False)
                    logger.debug("cache_eviction", evicted_key=evicted_key[:12])

    def get_stats(self) -> Dict:
        """Return cache performance stats."""
        with self._lock:
            total = self._hits + self._misses
            return {
                "size": len(self._cache),
                "max_size": self._max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(self._hits / total, 4) if total > 0 else 0.0,
                "ttl_seconds": self._ttl,
            }

    def clear(self):
        """Flush the entire cache."""
        with self._lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0
            logger.info("cache_cleared")


# Global singleton
llm_cache = LLMCache()
