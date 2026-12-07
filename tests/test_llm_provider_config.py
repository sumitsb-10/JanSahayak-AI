"""Provider configuration: fallback wiring and independent embeddings (offline)."""
from __future__ import annotations

import pytest
from langchain_core.runnables import RunnableLambda, RunnableWithFallbacks

import config
from agents import llm_factory


def _set_keys(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_API_KEY", "test-google-key")
    monkeypatch.setattr(config, "GROQ_API_KEY", "test-groq-key")


def test_no_fallback_returns_primary_only(monkeypatch):
    _set_keys(monkeypatch)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_FALLBACK_PROVIDER", "")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "gemini")

    built: list[str] = []

    def fake_build(provider, temperature, **kwargs):
        built.append(provider)
        return RunnableLambda(lambda _: f"{provider}-ok")

    monkeypatch.setattr(llm_factory, "_build_chat_model", fake_build)

    llm = llm_factory.get_llm()
    assert llm.invoke("hi") == "gemini-ok"
    assert built == ["gemini"]


def test_fallback_used_when_primary_raises(monkeypatch):
    _set_keys(monkeypatch)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_FALLBACK_PROVIDER", "groq")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "gemini")

    def fake_build(provider, temperature, **kwargs):
        retries.append((provider, kwargs.get("max_retries")))

        def call(_):
            if provider == "gemini":
                raise RuntimeError("429 quota exhausted")
            return "groq-ok"

        return RunnableLambda(call)

    retries: list[tuple[str, int | None]] = []
    monkeypatch.setattr(llm_factory, "_build_chat_model", fake_build)

    llm = llm_factory.get_llm()
    assert isinstance(llm, RunnableWithFallbacks)
    assert llm.invoke("hi") == "groq-ok"
    # Primary fails fast so the healthy fallback is used immediately.
    assert retries == [("gemini", 0), ("groq", 2)]


def test_primary_is_used_when_it_succeeds_despite_fallback(monkeypatch):
    _set_keys(monkeypatch)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_FALLBACK_PROVIDER", "groq")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "gemini")

    calls: list[str] = []

    def fake_build(provider, temperature, **kwargs):
        def call(_):
            calls.append(provider)
            return f"{provider}-ok"

        return RunnableLambda(call)

    monkeypatch.setattr(llm_factory, "_build_chat_model", fake_build)

    assert llm_factory.get_llm().invoke("hi") == "gemini-ok"
    assert calls == ["gemini"]


def test_both_keys_are_accepted_together(monkeypatch):
    _set_keys(monkeypatch)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_FALLBACK_PROVIDER", "groq")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "gemini")

    config.validate_api_keys()  # must not raise: both keys are usable


def test_unknown_fallback_provider_rejected(monkeypatch):
    _set_keys(monkeypatch)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_FALLBACK_PROVIDER", "bogus")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "gemini")

    with pytest.raises(RuntimeError, match="LLM_FALLBACK_PROVIDER"):
        config.validate_api_keys()


def test_missing_fallback_key_rejected_when_configured(monkeypatch):
    _set_keys(monkeypatch)
    monkeypatch.setattr(config, "GROQ_API_KEY", "")
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_FALLBACK_PROVIDER", "groq")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "gemini")

    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        config.validate_api_keys()


def test_unknown_embedding_provider_rejected(monkeypatch):
    _set_keys(monkeypatch)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_FALLBACK_PROVIDER", "")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "bogus")

    with pytest.raises(RuntimeError, match="EMBEDDING_PROVIDER"):
        config.validate_api_keys()


def test_embeddings_can_stay_gemini_while_chat_uses_groq(monkeypatch):
    import agents.vector_store as vector_store
    import agents.gemini_embeddings as gemini_embeddings

    monkeypatch.setattr(config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(config, "EMBEDDING_PROVIDER", "gemini")

    sentinel = object()
    monkeypatch.setattr(
        gemini_embeddings,
        "GeminiRESTEmbeddings",
        lambda api_key=None: sentinel,
    )

    assert vector_store._get_embeddings() is sentinel
