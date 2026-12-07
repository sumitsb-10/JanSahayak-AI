"""
tests/test_api.py
FastAPI TestClient integration tests for JanSahayak AI endpoints.
"""
import os
import sys
from unittest.mock import patch
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app
from agents.pipeline import NavigatorResult
from agents.eligibility_agent import EligibilityResult, CriterionEvidence
from agents.application_agent import ApplicationGuide

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "indexed_schemes" in data


def test_schemes_catalog_endpoint():
    res = client.get("/schemes")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 19
    assert len(data["schemes"]) >= 19
    first = data["schemes"][0]
    assert "category" in first
    assert "jurisdiction" in first
    assert "official_url" in first
    assert "overview" in first


def test_scheme_detail_endpoint():
    res = client.get("/schemes/pm_kisan")
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == "pm_kisan"
    assert data["official_url"].startswith("https://")
    assert len(data["required_documents"]) > 0

    missing = client.get("/schemes/nonexistent_scheme_xyz")
    assert missing.status_code == 404


def test_query_and_cases_lifecycle():
    mock_result = NavigatorResult(
        plain_summary="You may qualify for PM-KISAN.",
        eligible_scheme_count=1,
        scheme_titles=["PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)"],
        application_guides=[
            ApplicationGuide(
                scheme_id="pm_kisan",
                scheme_title="PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
                ministry="Ministry of Agriculture & Farmers Welfare",
                required_documents=["Aadhaar card", "Land ownership records"],
                application_steps=["Step 1: Visit pmkisan.gov.in"],
                apply_url="https://pmkisan.gov.in",
                helpline="155261",
                estimated_time="2-4 weeks",
                tips=["Keep Aadhaar linked to bank account"],
                matched_criteria=["Farmer family owning cultivable land"],
                notes="Meets core landholding farmer criteria",
            )
        ],
        eligibility_results=[
            EligibilityResult(
                scheme_id="pm_kisan",
                scheme_title="PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
                ministry="Ministry of Agriculture & Farmers Welfare",
                eligible=True,
                confidence="high",
                matched_criteria=["Farmer family owning cultivable land"],
                disqualifiers=[],
                notes="Meets core landholding farmer criteria",
                needs_more_info=False,
                data_completeness=95,
                official_url="https://pmkisan.gov.in",
                document_name="PM-KISAN Official Guidelines",
                criteria_evidence=[
                    CriterionEvidence(
                        criterion_id="pm_kisan_m_0",
                        citizen_info="35-year-old farmer in Maharashtra",
                        scheme_requirement="Farmer family owning cultivable land",
                        status="matched",
                        source_quotation="The family must own cultivable agricultural land.",
                        document_name="PM-KISAN Official Guidelines",
                        page_number=None,
                        section_heading="Eligibility Criteria",
                    )
                ],
            )
        ],
    )

    with patch("backend.main.run_pipeline", return_value=mock_result):
        q_res = client.post(
            "/query",
            json={
                "description": "I am a 35-year-old farmer in rural Maharashtra with 2 acres of land.",
                "save_case": True,
                "case_title": "Test Farmer Case",
            },
        )
    assert q_res.status_code == 200
    q_data = q_res.json()
    assert q_data["eligible_scheme_count"] == 1
    case_id = q_data["case_id"]
    assert case_id

    list_res = client.get("/cases")
    assert list_res.status_code == 200
    assert any(c["id"] == case_id for c in list_res.json())

    detail_res = client.get(f"/cases/{case_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["title"] == "Test Farmer Case"

    del_res = client.delete(f"/cases/{case_id}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True
