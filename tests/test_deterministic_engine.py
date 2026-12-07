"""
tests/test_deterministic_engine.py
Tests for structured profile validation, rule extraction, deterministic eligibility engine,
7-stage LangGraph pipeline, and document upload security.
"""
import os
import sys
from unittest.mock import patch
from langchain_core.documents import Document
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.models import CitizenProfileInput
from backend.main import app
from agents.profile_validator import validate_and_normalize_profile
from agents.rule_extractor import extract_scheme_rules
from agents.eligibility_engine import evaluate_scheme_rules

client = TestClient(app)


def test_profile_validator_preserves_unknowns():
    profile = validate_and_normalize_profile(
        "I am a small business owner looking for support."
    )
    assert profile.age is None
    assert profile.annual_income_inr is None
    assert profile.area_type is None


def test_profile_validator_extracts_explicit_income_and_age():
    profile = validate_and_normalize_profile(
        "I am a 35-year-old farmer in rural Maharashtra earning below 1 lakh per year."
    )
    assert profile.age == 35
    assert profile.area_type == "Rural"
    assert profile.occupation == "Farmer"
    assert profile.annual_income_inr == 99999


def test_deterministic_engine_unknown_never_eligible():
    doc = Document(
        page_content="PM-KISAN: Must own cultivable agricultural land. Aadhaar card mandatory.",
        metadata={"id": "pm_kisan", "title": "PM-KISAN", "ministry": "Agriculture"},
    )
    rules = extract_scheme_rules(doc)
    empty_profile = CitizenProfileInput()
    verdict = evaluate_scheme_rules(rules, empty_profile)
    assert verdict.eligible is False
    assert verdict.status == "NEEDS_MORE_INFORMATION"
    assert len(verdict.missing_information) > 0


def test_deterministic_engine_exclusion_overrides_match():
    doc = Document(
        page_content="PM-KISAN: Must own cultivable agricultural land. Government employees excluded.",
        metadata={"id": "pm_kisan", "title": "PM-KISAN", "ministry": "Agriculture"},
    )
    rules = extract_scheme_rules(doc)
    profile = CitizenProfileInput(
        occupation="Farmer",
        owns_agricultural_land=True,
        has_aadhaar=True,
        is_govt_employee=True,
        is_income_taxpayer=False,
    )
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.eligible is False
    assert verdict.status == "NOT_ELIGIBLE"
    assert any("Government" in d for d in verdict.disqualifiers)


def test_deterministic_engine_potentially_eligible():
    doc = Document(
        page_content="PM-KISAN: Must own cultivable agricultural land. Aadhaar card mandatory.",
        metadata={"id": "pm_kisan", "title": "PM-KISAN", "ministry": "Agriculture"},
    )
    rules = extract_scheme_rules(doc)
    profile = CitizenProfileInput(
        occupation="Farmer",
        owns_agricultural_land=True,
        has_aadhaar=True,
        is_govt_employee=False,
        is_income_taxpayer=False,
    )
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.eligible is True
    assert verdict.status == "POTENTIALLY_ELIGIBLE"
    assert verdict.confidence == "high"


def test_deterministic_engine_alternative_or_pathways():
    doc = Document(
        page_content="Stand-Up India: SC, ST or woman entrepreneur, 18 years+, greenfield enterprise.",
        metadata={"id": "standup_india", "title": "Stand-Up India", "ministry": "Finance"},
    )
    rules = extract_scheme_rules(doc)
    # General-category woman entrepreneur should pass via the Woman alternative pathway
    profile = CitizenProfileInput(
        age=28,
        gender="Woman",
        category="General",
        occupation="Tailor entrepreneur",
    )
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.eligible is True
    assert verdict.status == "REQUIRES_HUMAN_REVIEW"
    assert verdict.requires_human_review is True


def test_deterministic_engine_numeric_boundary():
    doc = Document(
        page_content="Atal Pension Yojana: Age 18 to 40 years, savings bank account.",
        metadata={"id": "nps_atal_pension", "title": "APY", "ministry": "Finance"},
    )
    rules = extract_scheme_rules(doc)
    too_old = CitizenProfileInput(
        age=45,
        has_bank_account=True,
        is_income_taxpayer=False,
        is_epfo_esic_member=False,
    )
    verdict = evaluate_scheme_rules(rules, too_old)
    assert verdict.eligible is False
    assert verdict.status == "NOT_ELIGIBLE"


def test_upload_validation_rejects_bad_extension_and_bad_pdf(monkeypatch):
    import config

    monkeypatch.setattr(config, "ADMIN_API_KEY", "test-secret")
    headers = {"x-admin-key": "test-secret"}
    bad_ext = client.post(
        "/documents/upload",
        files={"file": ("malware.exe", b"MZ1234", "application/octet-stream")},
        headers=headers,
    )
    assert bad_ext.status_code == 400

    bad_pdf = client.post(
        "/documents/upload",
        files={"file": ("fake.pdf", b"NOT_A_PDF", "application/pdf")},
        headers=headers,
    )
    assert bad_pdf.status_code == 400


def test_7_stage_pipeline_end_to_end():
    from agents.pipeline import run_pipeline
    from agents.explainer_agent import ExplainerOutput

    mock_docs = [
        Document(
            page_content="PM-KISAN: farmer family, cultivable agricultural land, Aadhaar card.",
            metadata={
                "id": "pm_kisan",
                "title": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
                "ministry": "Ministry of Agriculture & Farmers Welfare",
                "official_url": "https://pmkisan.gov.in",
                "document_name": "PM-KISAN Official Guidelines",
            },
        )
    ]

    with patch("agents.pipeline.run_retrieval_agent", return_value=mock_docs), \
         patch(
             "agents.pipeline.run_explainer_agent",
             return_value=ExplainerOutput(
                 plain_summary="You qualify for PM-KISAN.",
                 eligible_scheme_count=1,
                 scheme_titles=["PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)"],
             ),
         ):
        profile = CitizenProfileInput(
            age=40,
            gender="Man",
            occupation="Farmer",
            owns_agricultural_land=True,
            has_aadhaar=True,
            is_govt_employee=False,
            is_income_taxpayer=False,
            available_documents=["Aadhaar Card"],
        )
        res = run_pipeline("I am a 40-year-old farmer with land and Aadhaar.", profile=profile)
        assert res.eligible_scheme_count == 1
        assert res.eligibility_results[0].status == "POTENTIALLY_ELIGIBLE"
        assert len(res.eligibility_results[0].criteria_evidence) > 0
        assert res.application_guides[0].verified_url is True
