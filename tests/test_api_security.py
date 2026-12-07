"""API security: admin auth, uploads, CORS, rate limits, error hygiene."""
from __future__ import annotations

import time
from unittest.mock import patch

import pytest

import config


def _upload(client, name="scheme.txt", content=b"Eligibility Criteria:\n- rural households\n", key="secret"):
    headers = {"x-admin-key": key} if key is not None else {}
    return client.post(
        "/documents/upload",
        files={"file": (name, content, "text/plain")},
        headers=headers,
    )


def test_admin_endpoints_are_disabled_when_no_key_configured(client, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "")
    ingest = client.post("/ingest")
    upload = _upload(client, key=None)
    assert ingest.status_code == 503
    assert upload.status_code == 503
    assert "ADMIN_API_KEY" in ingest.json()["detail"]


def test_admin_endpoint_rejects_wrong_key(client, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    res = client.post("/ingest", headers={"x-admin-key": "wrong"})
    assert res.status_code == 401


def test_admin_endpoint_accepts_correct_key(client, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    with patch("backend.main._run_ingest") as run_ingest:
        res = client.post("/ingest", headers={"x-admin-key": "secret"})
    assert res.status_code == 200
    assert res.json()["message"]


def test_upload_accepts_valid_text_file(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    res = _upload(client)
    assert res.status_code == 200
    assert res.json()["uploaded"] is True
    assert (tmp_path / "scheme.txt").read_bytes().startswith(b"Eligibility")


def test_upload_rejects_unsupported_extension(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    res = _upload(client, name="malware.exe", content=b"MZ1234")
    assert res.status_code == 400


def test_upload_rejects_empty_file(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    res = _upload(client, name="empty.txt", content=b"")
    assert res.status_code == 400


def test_upload_rejects_oversized_file(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 8)
    res = _upload(client, name="big.txt", content=b"x" * 64)
    assert res.status_code == 413


def test_upload_rejects_fake_pdf_signature(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    res = _upload(client, name="fake.pdf", content=b"NOT_A_PDF")
    assert res.status_code == 400


def test_upload_accepts_pdf_magic_bytes(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    res = _upload(client, name="real.pdf", content=b"%PDF-1.4\n%fake body")
    assert res.status_code == 200


def test_upload_sanitizes_path_traversal_filename(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    res = _upload(client, name="../../evil.txt", content=b"hostile")
    assert res.status_code == 200
    saved_name = res.json()["filename"]
    assert ".." not in saved_name
    assert "/" not in saved_name and "\\" not in saved_name
    assert not (tmp_path.parent.parent / "evil.txt").exists()


def test_cors_allows_configured_origin(client):
    origin = "http://localhost:5173"
    res = client.get("/health", headers={"Origin": origin})
    assert res.headers.get("access-control-allow-origin") == origin


def test_cors_does_not_allow_unknown_origin(client):
    res = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in res.headers


def test_rate_limit_returns_429_with_retry_after(client, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_API_KEY", "secret")
    monkeypatch.setattr(config, "RATE_LIMIT_PER_MINUTE", 2)
    with patch("backend.main._run_ingest"):
        first = client.post("/ingest", headers={"x-admin-key": "secret"})
        second = client.post("/ingest", headers={"x-admin-key": "secret"})
        third = client.post("/ingest", headers={"x-admin-key": "secret"})
    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert int(third.headers["retry-after"]) >= 1


def test_query_pipeline_timeout_returns_504(client, monkeypatch):
    monkeypatch.setattr(config, "PIPELINE_TIMEOUT_SECONDS", 0.05)

    def slow_pipeline(*args, **kwargs):
        time.sleep(0.4)
        raise AssertionError("should have timed out")

    with patch("backend.main.run_pipeline", side_effect=slow_pipeline):
        res = client.post("/query", json={"description": "I am a 40 year old farmer with land."})
    assert res.status_code == 504
    assert "timed out" in res.json()["detail"].lower()


def test_query_internal_error_does_not_leak_details(client):
    with patch(
        "backend.main.run_pipeline",
        side_effect=RuntimeError("postgres password=hunter2 at C:\\secret\\db"),
    ):
        res = client.post("/query", json={"description": "I am a 40 year old farmer with land."})
    assert res.status_code == 500
    body = res.text
    assert "hunter2" not in body
    assert "C:\\secret" not in body


def test_schemes_error_does_not_leak_internal_details(client):
    with patch(
        "backend.main.get_scheme_catalog",
        side_effect=RuntimeError("internal path C:\\secret\\catalog"),
    ):
        res = client.get("/schemes")
    assert res.status_code == 500
    assert "C:\\secret" not in res.text


def test_api_keys_never_appear_in_responses(client, monkeypatch):
    fake_key = "AIzaSyFAKE_TEST_KEY_SHOULD_NEVER_LEAK_123456"
    monkeypatch.setattr(config, "GOOGLE_API_KEY", fake_key)
    monkeypatch.setattr(config, "GROQ_API_KEY", "gsk_FAKE_TEST_KEY_SHOULD_NEVER_LEAK")

    paths = ["/health", "/schemes", "/schemes/pm_kisan", "/cases", "/openapi.json"]
    for path in paths:
        res = client.get(path)
        assert fake_key not in res.text, f"API key leaked from {path}"
        assert "gsk_FAKE_TEST_KEY" not in res.text, f"API key leaked from {path}"


def test_query_rejects_short_description(client):
    res = client.post("/query", json={"description": "short"})
    assert res.status_code == 422


def test_query_rejects_out_of_range_age(client):
    res = client.post(
        "/query",
        json={"description": "I am a farmer looking for support.", "profile": {"age": 130}},
    )
    assert res.status_code == 422
