"""
Backward-compatible LLM utility.
Delegates to the new LLMOps fallback system.
"""

from .llmops.fallback import get_llm


def get_llm_instance(provider: str = None):
    """
    Get an LLM instance. Returns (llm, provider_name).
    For backward compatibility — new code should use services.call_llm().
    """
    return get_llm(provider=provider)
