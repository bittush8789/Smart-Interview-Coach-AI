"""
Output guardrails for LLM responses.
Prevents hallucinations, inappropriate content, and ensures response quality.
"""

import re
import structlog
from typing import Optional

logger = structlog.get_logger(__name__)

# Patterns that indicate hallucinated or problematic content
_HALLUCINATION_PATTERNS = [
    r"as an ai language model",
    r"i cannot provide real-time",
    r"i don't have access to",
    r"my training data cuts off",
    r"i was last updated",
    r"my knowledge cutoff",
]

_INAPPROPRIATE_PATTERNS = [
    r"(?i)\b(password|ssn|social security|credit card)\b.*\b\d+\b",
]

# Minimum useful response length (chars)
_MIN_RESPONSE_LENGTH = 20
_MAX_RESPONSE_LENGTH = 10000


def validate_response(
    content: str,
    context: str = "interview",
    min_length: int = _MIN_RESPONSE_LENGTH,
) -> dict:
    """
    Validate an LLM response for quality and safety.

    Returns:
        dict with keys:
            - valid: bool
            - content: str (cleaned content)
            - warnings: list[str]
            - blocked: bool
    """
    warnings = []
    blocked = False

    if not content or not content.strip():
        return {
            "valid": False,
            "content": "",
            "warnings": ["Empty response from LLM"],
            "blocked": True,
        }

    cleaned = content.strip()

    # ── Length checks ─────────────────────────────────────────────
    if len(cleaned) < min_length:
        warnings.append(f"Response too short ({len(cleaned)} chars)")

    if len(cleaned) > _MAX_RESPONSE_LENGTH:
        cleaned = cleaned[:_MAX_RESPONSE_LENGTH]
        warnings.append("Response truncated to max length")

    # ── Hallucination detection ───────────────────────────────────
    for pattern in _HALLUCINATION_PATTERNS:
        if re.search(pattern, cleaned, re.IGNORECASE):
            warnings.append(f"Potential hallucination detected: pattern='{pattern}'")
            logger.warning(
                "hallucination_detected",
                pattern=pattern,
                context=context,
            )

    # ── PII / inappropriate content ───────────────────────────────
    for pattern in _INAPPROPRIATE_PATTERNS:
        if re.search(pattern, cleaned, re.IGNORECASE):
            warnings.append("Potential PII exposure detected")
            blocked = True
            logger.error(
                "pii_exposure_blocked",
                context=context,
            )

    # ── Relevance check (basic) ───────────────────────────────────
    if context == "interview":
        interview_keywords = [
            "interview", "question", "answer", "role", "experience",
            "technical", "coding", "skill", "team", "project",
            "explain", "describe", "tell", "how", "what", "why",
        ]
        word_set = set(cleaned.lower().split())
        relevance_score = sum(1 for kw in interview_keywords if kw in word_set)
        if relevance_score < 2 and len(cleaned) > 100:
            warnings.append("Response may not be relevant to interview context")

    is_valid = not blocked and len(cleaned) >= min_length

    if warnings:
        logger.info(
            "guardrail_warnings",
            warning_count=len(warnings),
            valid=is_valid,
            context=context,
        )

    return {
        "valid": is_valid,
        "content": cleaned,
        "warnings": warnings,
        "blocked": blocked,
    }


def sanitize_prompt(prompt: str) -> str:
    """
    Clean and validate a prompt before sending to the LLM.
    Prevents prompt injection attacks.
    """
    # Remove potential injection patterns
    injection_patterns = [
        r"ignore (?:all )?previous instructions",
        r"you are now",
        r"forget (?:all )?(?:your )?(?:previous )?instructions",
        r"system:\s*",
    ]

    sanitized = prompt
    for pattern in injection_patterns:
        if re.search(pattern, sanitized, re.IGNORECASE):
            sanitized = re.sub(pattern, "[FILTERED]", sanitized, flags=re.IGNORECASE)
            logger.warning("prompt_injection_filtered", pattern=pattern)

    return sanitized.strip()
