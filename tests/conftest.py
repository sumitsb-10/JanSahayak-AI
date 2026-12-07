"""Shared pytest fixtures for the JanSahayak AI QA suite."""
from __future__ import annotations

import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

DATASET_PATH = os.path.join(ROOT, "evaluation", "dataset.json")


@pytest.fixture(scope="session")
def dataset() -> list[dict]:
    with open(DATASET_PATH, encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Keep the in-memory limiter deterministic across tests."""
    try:
        from backend import rate_limit

        rate_limit.reset()
    except (ImportError, AttributeError):
        pass
    yield


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from backend.main import app

    return TestClient(app)


def scheme_document(scheme_id: str):
    """Build a Document for a corpus scheme, mirroring retrieval enrichment."""
    from langchain_core.documents import Document
    from backend.scheme_catalog import get_scheme_by_id

    cat = get_scheme_by_id(scheme_id)
    assert cat is not None, f"Unknown scheme id: {scheme_id}"
    return Document(
        page_content=cat["content"],
        metadata={
            "id": cat["id"],
            "title": cat["title"],
            "ministry": cat["ministry"],
            "official_url": cat["official_url"],
            "document_name": f"{cat['title']} — Official Guidelines",
            "source": "sample_schemes",
        },
    )
