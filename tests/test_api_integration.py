"""API integration: response schema, evidence and case lifecycle."""
from __future__ import annotations

from unittest.mock import patch

from agents.pipeline import NavigatorResult
from agents.eligibility_agent import EligibilityResult, CriterionEvidence
from agents.application_agent import ApplicationGuide


def _mock_result() -> NavigatorResult:
    return NavigatorResult(
        plain_summary="You may qualify for PM-KISAN.",
        eligible_scheme_count=1,
        scheme_titles=["PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)"],
        application_guides=[
            ApplicationGuide(
                scheme_id="pm_kisan",
                scheme_title="PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
                ministry="Ministry of Agriculture & Farmers Welfare",
                required_documents=["Aadhaar card", "Land ownership records"],
                missing_documents=["Land ownership records"],
                application_steps=["Step 1: Visit pmkisan.gov.in"],
                apply_url="https://pmkisan.gov.in",
                verified_url=True,
                helpline="155261",
                verified_helpline=True,
                estimated_time="2-4 weeks",
                tips=["Keep Aadhaar linked"],
                matched_criteria=["Family must own cultivable agricultural land"],
                notes="Core criteria matched",
            )
        ],
        eligibility_results=[
            EligibilityResult(
                scheme_id="pm_kisan",
                scheme_title="PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
                ministry="Ministry of Agriculture & Farmers Welfare",
                eligible=True,
                confidence="high",
                status="POTENTIALLY_ELIGIBLE",
                matched_criteria=["Family must own cultivable agricultural land"],
                notes="Core criteria matched",
                data_completeness=100,
                official_url="https://pmkisan.gov.in",
                document_name="PM-KISAN Official Guidelines",
                criteria_evidence=[
                    CriterionEvidence(
                        criterion_id="pm_kisan_r1",
                        citizen_info="owns_agricultural_land: True",
                        scheme_requirement="Family must own cultivable agricultural land",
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


def test_query_response_schema_and_evidence(client):
    with patch("backend.main.run_pipeline", return_value=_mock_result()):
        res = client.post(
            "/query",
            json={
                "description": "I am a 35-year-old farmer in rural Maharashtra with 2 acres of land.",
                "profile": {
                    "age": 35,
                    "occupation": "Farmer",
                    "owns_agricultural_land": True,
                    "has_aadhaar": True,
                },
            },
        )
    assert res.status_code == 200
    data = res.json()
    assert data["eligible_scheme_count"] == 1
    assert data["requires_human_review"] is False
    result = data["eligibility_results"][0]
    assert result["status"] == "POTENTIALLY_ELIGIBLE"
    assert result["criteria_evidence"][0]["source_quotation"]
    assert result["criteria_evidence"][0]["document_name"]
    guide = data["application_guides"][0]
    assert guide["verified_url"] is True
    assert guide["verified_helpline"] is True
    assert guide["missing_documents"] == ["Land ownership records"]


def test_schemes_list_contains_catalog_metadata(client):
    res = client.get("/schemes")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 19
    scheme = data["schemes"][0]
    for key in ("id", "title", "ministry", "category", "official_url", "content"):
        assert key in scheme


def test_unknown_scheme_returns_404(client):
    assert client.get("/schemes/does_not_exist").status_code == 404


def test_cases_lifecycle_round_trip(client):
    payload = {
        "title": "QA Integration Case",
        "status": "completed",
        "description": "I am a 35-year-old farmer in rural Maharashtra with 2 acres of land.",
        "citizen_profile": {"age": 35, "occupation": "Farmer"},
        "result": {"eligible_scheme_count": 1, "plain_summary": "PM-KISAN may apply"},
    }
    created = client.post("/cases", json=payload)
    assert created.status_code == 200
    case_id = created.json()["id"]
    try:
        listed = client.get("/cases")
        assert any(c["id"] == case_id for c in listed.json())
        detail = client.get(f"/cases/{case_id}")
        assert detail.status_code == 200
        assert detail.json()["title"] == "QA Integration Case"
        assert detail.json()["result"]["eligible_scheme_count"] == 1
    finally:
        assert client.delete(f"/cases/{case_id}").status_code == 200
    assert client.get(f"/cases/{case_id}").status_code == 404


def test_save_case_via_query_persists_evidence(client):
    with patch("backend.main.run_pipeline", return_value=_mock_result()):
        res = client.post(
            "/query",
            json={
                "description": "I am a 35-year-old farmer in rural Maharashtra with 2 acres of land.",
                "save_case": True,
                "case_title": "QA Query Case",
            },
        )
    assert res.status_code == 200
    case_id = res.json()["case_id"]
    assert case_id
    try:
        detail = client.get(f"/cases/{case_id}").json()
        assert detail["result"]["eligibility_results"][0]["criteria_evidence"][0][
            "source_quotation"
        ]
    finally:
        client.delete(f"/cases/{case_id}")
