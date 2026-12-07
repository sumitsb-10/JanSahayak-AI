"""Retrieval relevance guard and PII-safe logging."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda


def _fake_retriever(docs):
    retriever = MagicMock()
    retriever.invoke.return_value = docs
    return retriever


def _run(description, docs, expanded="farmer cultivable land income support"):
    with patch("agents.retrieval_agent.get_llm", return_value=RunnableLambda(lambda _: expanded)), patch(
        "agents.retrieval_agent.get_retriever", return_value=_fake_retriever(docs)
    ):
        from agents.retrieval_agent import run_retrieval_agent

        return run_retrieval_agent(description)


def test_irrelevant_schemes_are_filtered_out():
    relevant = Document(
        page_content="PM-KISAN supports farmer families owning cultivable agricultural land.",
        metadata={"id": "pm_kisan", "title": "PM-KISAN", "tags": "farmer, agriculture, land"},
    )
    irrelevant = Document(
        page_content="Personal car loan for salaried employees at low interest rate.",
        metadata={"id": "car_loan", "title": "Personal Car Loan", "tags": "car, loan, vehicle"},
    )
    docs = _run("I am a farmer with cultivable agricultural land.", [relevant, irrelevant])
    ids = [d.metadata["id"] for d in docs]
    assert "pm_kisan" in ids
    assert "car_loan" not in ids


def test_relevance_filter_falls_back_when_everything_is_low_overlap():
    docs = [
        Document(
            page_content="Unrelated content alpha beta gamma.",
            metadata={"id": "alpha", "title": "Alpha", "tags": "alpha"},
        )
    ]
    result = _run("I am a farmer with land.", docs)
    assert [d.metadata["id"] for d in result] == ["alpha"]


def test_retriever_logs_do_not_contain_expanded_citizen_query(capsys):
    secret_query = "SENSITIVE_FARMER_LOCATION_AND_IDENTITY_TOKEN"
    docs = [
        Document(
            page_content="PM-KISAN supports farmer families with cultivable land.",
            metadata={"id": "pm_kisan", "title": "PM-KISAN", "tags": "farmer, land"},
        )
    ]
    _run("I am a farmer with land.", docs, expanded=secret_query)
    captured = capsys.readouterr().out
    assert secret_query not in captured
    assert "sensitive_farmer_location" not in captured.lower()
