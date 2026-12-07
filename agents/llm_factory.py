"""
agents/llm_factory.py
Returns a configured LangChain chat model based on LLM_PROVIDER in .env.
Supports Gemini (free tier) and Groq (free tier) with bounded timeouts,
rate-limit-aware retries, and an optional automatic fallback provider.
"""
from __future__ import annotations

from typing import Callable, TypeVar
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable
from tenacity import retry, stop_after_attempt, wait_exponential_jitter
import config

T = TypeVar("T")


def _build_chat_model(
    provider: str,
    temperature: float,
    max_retries: int = 2,
) -> BaseChatModel:
    """Construct one provider's chat model. Never falls back."""
    provider = (provider or "").strip().lower()

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=temperature,
            timeout=config.LLM_TIMEOUT_SECONDS,
            max_retries=max_retries,
        )

    if provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=config.GROQ_MODEL,
            groq_api_key=config.GROQ_API_KEY,
            temperature=temperature,
            timeout=config.LLM_TIMEOUT_SECONDS,
            max_retries=max_retries,
        )

    raise ValueError(
        f"Unsupported LLM provider '{provider}'. Choose 'gemini' or 'groq'."
    )


def get_llm(temperature: float = 0.2) -> Runnable:
    """
    Return the configured LLM as a Runnable.

    If LLM_FALLBACK_PROVIDER is set (e.g. "groq"), the primary model is wrapped
    with LangChain's automatic fallback. The fallback runs when the primary
    raises (rate limit, quota, timeout, provider outage).

    With a fallback configured, the primary gets no internal retries: a failing
    primary yields to the healthy fallback immediately instead of spending up to
    a minute on hidden provider backoff. The fallback keeps its own retries.
    """
    config.validate_api_keys()
    provider = (config.LLM_PROVIDER or "").strip().lower()

    fallback_provider = (config.LLM_FALLBACK_PROVIDER or "").strip().lower()
    has_fallback = bool(fallback_provider and fallback_provider != provider)

    primary = _build_chat_model(
        provider,
        temperature,
        max_retries=0 if has_fallback else 2,
    )
    if has_fallback:
        fallback = _build_chat_model(fallback_provider, temperature, max_retries=2)
        return primary.with_fallbacks([fallback])

    return primary


def invoke_with_backoff(fn: Callable[[], T]) -> T:
    """Execute an LLM call with rate-limit-aware exponential backoff and jitter."""
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=1.5, max=12.0),
        reraise=True,
    )
    def _run() -> T:
        return fn()

    return _run()
