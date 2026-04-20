"""
Multi-provider LLM fallback system.
Tries providers in priority order: primary → fallback chain.
Includes automatic retry with exponential backoff.
"""

import time
import structlog
from typing import Optional
from langchain_groq import ChatGroq

from ..config import settings

logger = structlog.get_logger(__name__)

# Provider registry — maps provider name → factory function
_PROVIDER_FACTORIES = {}


def _create_groq_llm(temperature: float = None, max_tokens: int = None):
    """Create a Groq LLM instance."""
    if not settings.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is not configured")
    return ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=temperature or settings.DEFAULT_TEMPERATURE,
        max_tokens=max_tokens or settings.MAX_TOKENS,
        timeout=settings.REQUEST_TIMEOUT,
    )


def _create_google_llm(temperature: float = None, max_tokens: int = None):
    """Create a Google Gemini LLM instance."""
    if not settings.GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY is not configured")
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.GOOGLE_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=temperature or settings.DEFAULT_TEMPERATURE,
            max_output_tokens=max_tokens or settings.MAX_TOKENS,
        )
    except ImportError:
        raise ImportError("Install langchain-google-genai: pip install langchain-google-genai")


def _create_openai_llm(temperature: float = None, max_tokens: int = None):
    """Create an OpenAI LLM instance."""
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not configured")
    try:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=temperature or settings.DEFAULT_TEMPERATURE,
            max_tokens=max_tokens or settings.MAX_TOKENS,
            timeout=settings.REQUEST_TIMEOUT,
        )
    except ImportError:
        raise ImportError("Install langchain-openai: pip install langchain-openai")


# Register providers
_PROVIDER_FACTORIES = {
    "groq": _create_groq_llm,
    "google": _create_google_llm,
    "openai": _create_openai_llm,
}


def get_llm(
    provider: Optional[str] = None,
    temperature: float = None,
    max_tokens: int = None,
):
    """
    Get an LLM instance with automatic fallback.

    Tries the specified/primary provider first, then walks the fallback chain.
    Returns tuple of (llm_instance, provider_name).
    """
    providers_to_try = []

    if provider:
        providers_to_try.append(provider)
    else:
        providers_to_try.append(settings.PRIMARY_PROVIDER)

    # Add fallbacks
    for fb in settings.FALLBACK_PROVIDERS:
        if fb not in providers_to_try:
            providers_to_try.append(fb)

    last_error = None
    for prov in providers_to_try:
        factory = _PROVIDER_FACTORIES.get(prov)
        if not factory:
            logger.warning("unknown_provider", provider=prov)
            continue

        try:
            llm = factory(temperature=temperature, max_tokens=max_tokens)
            logger.info("llm_provider_selected", provider=prov)
            return llm, prov
        except (ValueError, ImportError) as e:
            logger.warning(
                "provider_unavailable",
                provider=prov,
                reason=str(e),
            )
            last_error = e
            continue
        except Exception as e:
            logger.error(
                "provider_init_failed",
                provider=prov,
                error=str(e),
            )
            last_error = e
            continue

    raise RuntimeError(
        f"All LLM providers failed. Last error: {last_error}. "
        f"Tried: {providers_to_try}. "
        "Ensure at least one API key is set in .env"
    )


def invoke_with_fallback(
    prompt: str,
    temperature: float = None,
    max_tokens: int = None,
    max_retries: int = 2,
) -> dict:
    """
    Invoke LLM with automatic fallback and retry logic.

    Returns dict with:
        - content: str (the response text)
        - provider: str (which provider succeeded)
        - latency_ms: float (wall-clock time)
        - tokens_used: int (estimated)
    """
    providers_to_try = [settings.PRIMARY_PROVIDER] + [
        p for p in settings.FALLBACK_PROVIDERS
        if p != settings.PRIMARY_PROVIDER
    ]

    last_error = None
    for prov in providers_to_try:
        factory = _PROVIDER_FACTORIES.get(prov)
        if not factory:
            continue

        for attempt in range(max_retries + 1):
            try:
                llm = factory(temperature=temperature, max_tokens=max_tokens)

                start_time = time.perf_counter()
                response = llm.invoke(prompt)
                elapsed_ms = (time.perf_counter() - start_time) * 1000

                content = response.content if hasattr(response, "content") else str(response)

                # Estimate tokens (rough: 1 token ≈ 4 chars)
                tokens_est = (len(prompt) + len(content)) // 4

                logger.info(
                    "llm_invocation_success",
                    provider=prov,
                    latency_ms=round(elapsed_ms, 2),
                    tokens_estimated=tokens_est,
                    attempt=attempt + 1,
                )

                return {
                    "content": content,
                    "provider": prov,
                    "latency_ms": round(elapsed_ms, 2),
                    "tokens_used": tokens_est,
                    "model": getattr(llm, "model_name", getattr(llm, "model", "unknown")),
                }

            except Exception as e:
                last_error = e
                wait = 0.5 * (2 ** attempt)  # Exponential backoff
                logger.warning(
                    "llm_invocation_retry",
                    provider=prov,
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    error=str(e),
                    backoff_seconds=wait,
                )
                if attempt < max_retries:
                    time.sleep(wait)

    raise RuntimeError(
        f"All LLM invocations failed after retries. Last error: {last_error}"
    )
