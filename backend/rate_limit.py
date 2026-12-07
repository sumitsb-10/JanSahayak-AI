"""backend/rate_limit.py
Small in-process sliding-window rate limiter for expensive POST endpoints.

This is deliberately simple (no Redis) because JanSahayak AI runs as a single
process in this deployment. It is a safeguard against accidental or scripted
abuse, not a distributed quota system.
"""
from __future__ import annotations

import threading
import time

from fastapi import HTTPException, Request

import config

_WINDOW_SECONDS = 60.0
_HITS: dict[str, list[float]] = {}
_LOCK = threading.Lock()


def reset() -> None:
    """Clear all buckets (used by tests and after configuration changes)."""
    with _LOCK:
        _HITS.clear()


def check(identifier: str, limit: int, now: float | None = None) -> tuple[bool, int]:
    """Record a hit. Returns (allowed, retry_after_seconds)."""
    current = time.monotonic() if now is None else now
    with _LOCK:
        bucket = [t for t in _HITS.get(identifier, []) if current - t < _WINDOW_SECONDS]
        if len(bucket) >= limit:
            retry_after = max(1, int(_WINDOW_SECONDS - (current - bucket[0])) + 1)
            _HITS[identifier] = bucket
            return False, retry_after
        bucket.append(current)
        _HITS[identifier] = bucket
        return True, 0


def enforce_rate_limit(request: Request) -> None:
    """FastAPI dependency enforcing a per-client-IP request budget."""
    if not config.RATE_LIMIT_ENABLED:
        return

    limit = max(1, int(config.RATE_LIMIT_PER_MINUTE))
    client_host = request.client.host if request.client else "unknown"
    allowed, retry_after = check(client_host, limit)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please wait a moment and try again.",
            headers={"Retry-After": str(retry_after)},
        )
