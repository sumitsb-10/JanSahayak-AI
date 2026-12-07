"""
evaluation/check_providers.py
Opt-in LIVE connectivity check for the configured LLM providers.

Unlike the pytest suite, this script makes real API calls (and therefore needs
valid keys). It never prints or logs the keys themselves.

Usage:
    python evaluation/check_providers.py
    python evaluation/check_providers.py --json
    python evaluation/check_providers.py --provider groq
    python evaluation/check_providers.py --no-embeddings

Exit code is 0 only when every requested check passes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config
from agents.llm_factory import _build_chat_model

_PROMPT = "Reply with exactly the two letters: OK"


def _key_state(provider: str) -> tuple[bool, str]:
    """Return (present, reason) without exposing the key value."""
    key = config.GOOGLE_API_KEY if provider == "gemini" else config.GROQ_API_KEY
    if not key:
        return False, "missing from .env"
    if key.startswith("your_") or key.startswith("AIza...") or key.startswith("gsk_..."):
        return False, "placeholder value in .env"
    return True, ""


def _check_chat(provider: str) -> dict:
    provider = provider.strip().lower()
    model = config.GEMINI_MODEL if provider == "gemini" else config.GROQ_MODEL
    present, reason = _key_state(provider)
    if not present:
        return {
            "kind": "chat",
            "provider": provider,
            "model": model,
            "ok": False,
            "error": f"API key {reason}",
        }

    started = time.perf_counter()
    try:
        llm = _build_chat_model(provider, temperature=0.0, max_retries=0)
        response = llm.invoke(_PROMPT)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        text = getattr(response, "content", "")
        if isinstance(text, list):
            text = " ".join(str(part) for part in text)
        text = str(text).strip()
        return {
            "kind": "chat",
            "provider": provider,
            "model": model,
            "ok": bool(text),
            "latency_ms": elapsed_ms,
            "response": text[:40],
        }
    except Exception as exc:  # noqa: BLE001 - surface provider errors verbatim
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        return {
            "kind": "chat",
            "provider": provider,
            "model": model,
            "ok": False,
            "latency_ms": elapsed_ms,
            "error": f"{type(exc).__name__}: {str(exc)[:300]}",
        }


def _check_embeddings() -> dict:
    provider = (config.EMBEDDING_PROVIDER or config.LLM_PROVIDER).strip().lower()
    if provider == "gemini":
        present, reason = _key_state("gemini")
        if not present:
            return {
                "kind": "embeddings",
                "provider": "gemini",
                "ok": False,
                "error": f"GOOGLE_API_KEY {reason}",
            }
        started = time.perf_counter()
        try:
            from agents.gemini_embeddings import GeminiRESTEmbeddings

            vector = GeminiRESTEmbeddings().embed_query("provider health check")
            return {
                "kind": "embeddings",
                "provider": "gemini",
                "ok": len(vector) > 0,
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "dimensions": len(vector),
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "kind": "embeddings",
                "provider": "gemini",
                "ok": False,
                "error": f"{type(exc).__name__}: {str(exc)[:300]}",
            }

    if provider in {"local", "groq", "sentence-transformers", "sentence_transformers"}:
        return {
            "kind": "embeddings",
            "provider": "local",
            "ok": True,
            "skipped": True,
            "note": "Local embeddings are not downloaded by this check.",
        }

    return {
        "kind": "embeddings",
        "provider": provider,
        "ok": False,
        "error": f"Unknown EMBEDDING_PROVIDER '{provider}'",
    }


def _requested_chat_providers(explicit: str | None) -> list[str]:
    if explicit:
        return [explicit.strip().lower()]
    providers = [(config.LLM_PROVIDER or "").strip().lower()]
    fallback = (config.LLM_FALLBACK_PROVIDER or "").strip().lower()
    if fallback and fallback not in providers:
        providers.append(fallback)
    return [p for p in providers if p]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--provider",
        choices=["gemini", "groq"],
        help="Check only this chat provider instead of the configured primary+fallback.",
    )
    parser.add_argument("--no-embeddings", action="store_true", help="Skip embedding check.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    parser.add_argument("--out", help="Also write the JSON payload to this path.")
    args = parser.parse_args()

    chat_results = [_check_chat(p) for p in _requested_chat_providers(args.provider)]
    results = list(chat_results)
    if not args.no_embeddings:
        results.append(_check_embeddings())

    failures = [r for r in results if not r.get("ok") and not r.get("skipped")]
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "config": {
            "llm_provider": config.LLM_PROVIDER,
            "llm_fallback_provider": config.LLM_FALLBACK_PROVIDER,
            "embedding_provider": config.EMBEDDING_PROVIDER,
            "gemini_model": config.GEMINI_MODEL,
            "groq_model": config.GROQ_MODEL,
        },
        "checks": results,
        "passed": len(results) - len(failures),
        "failed": len(failures),
    }

    if args.out:
        out_dir = os.path.dirname(os.path.abspath(args.out))
        os.makedirs(out_dir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
            fh.write("\n")

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print("JanSahayak AI — live provider check")
        print(
            f"Primary: {config.LLM_PROVIDER}   "
            f"Fallback: {config.LLM_FALLBACK_PROVIDER or '(none)'}   "
            f"Embeddings: {config.EMBEDDING_PROVIDER}"
        )
        print("")
        for result in results:
            if result.get("skipped"):
                print(f"[skip] {result['kind']:10} {result['provider']:6} {result.get('note', '')}")
            elif result.get("ok"):
                latency = result.get("latency_ms")
                detail = (
                    f"{result.get('dimensions')} dims"
                    if result["kind"] == "embeddings"
                    else f"response={result.get('response')!r}"
                )
                print(
                    f"[ok]   {result['kind']:10} {result['provider']:6} "
                    f"{result.get('model', ''):24} {latency:>7} ms  {detail}"
                )
            else:
                print(
                    f"[FAIL] {result['kind']:10} {result['provider']:6} "
                    f"{result.get('model', ''):24} {result.get('error', '')}"
                )
        print("")
        print(f"Result: {len(results) - len(failures)}/{len(results)} checks passed")
        if failures:
            print("Fix the failing provider configuration before relying on it.")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
