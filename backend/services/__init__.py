"""
Unified LLM service — the single interface the application uses for all LLM calls.
Combines fallback, caching, guardrails, and token tracking.
"""

from ..config import settings
from ..llmops.fallback import get_llm, invoke_with_fallback
from ..llmops.cache import llm_cache
from ..llmops.guardrails import validate_response, sanitize_prompt
from ..llmops.token_tracker import token_tracker, InvocationRecord

import structlog

logger = structlog.get_logger(__name__)


def call_llm(
    prompt: str,
    session_id: str = None,
    step: int = None,
    use_cache: bool = True,
    temperature: float = None,
    context: str = "interview",
) -> dict:
    """
    High-level LLM invocation with full production pipeline:
    1. Sanitize prompt (anti-injection)
    2. Check cache
    3. Call LLM with fallback
    4. Validate response (guardrails)
    5. Track tokens/cost
    6. Cache result

    Returns:
        dict with keys: content, provider, latency_ms, tokens_used, model, cached, warnings
    """
    temp = temperature or settings.DEFAULT_TEMPERATURE

    # Step 1: Sanitize
    safe_prompt = sanitize_prompt(prompt)

    # Step 2: Cache lookup
    if use_cache:
        cached = llm_cache.get(safe_prompt, settings.PRIMARY_PROVIDER, temp)
        if cached:
            logger.info("llm_cache_hit", session_id=session_id, step=step)
            return {**cached, "cached": True, "warnings": []}

    # Step 3: Invoke with fallback
    result = invoke_with_fallback(
        prompt=safe_prompt,
        temperature=temp,
        max_tokens=settings.MAX_TOKENS,
    )

    # Step 4: Guardrail validation
    validation = validate_response(result["content"], context=context)
    if validation["blocked"]:
        logger.error(
            "response_blocked_by_guardrails",
            session_id=session_id,
            warnings=validation["warnings"],
        )
        # Return a safe fallback message
        result["content"] = (
            "I apologize, but I need to rephrase that. "
            "Let me ask you a relevant interview question instead. "
            "Could you describe a challenging project you've worked on recently?"
        )
    else:
        result["content"] = validation["content"]

    # Step 5: Track tokens
    token_tracker.record(InvocationRecord(
        provider=result["provider"],
        model=result.get("model", "unknown"),
        tokens_used=result["tokens_used"],
        latency_ms=result["latency_ms"],
        session_id=session_id,
        step=step,
        success=True,
    ))

    # Step 6: Cache the result
    if use_cache and not validation["blocked"]:
        llm_cache.set(safe_prompt, result["provider"], temp, result)

    return {
        **result,
        "cached": False,
        "warnings": validation["warnings"],
    }


def get_llm_for_crew(provider: str = None):
    """
    Get a raw LLM instance for CrewAI agents.
    CrewAI manages its own invocation, so we just provide the model.
    """
    llm, provider_name = get_llm(provider=provider)
    return llm, provider_name
