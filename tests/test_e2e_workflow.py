"""End-to-end 7-stage workflow with deterministic verdicts (no live LLM)."""
from __future__ import annotations

from unittest.mock import patch

from backend.models import CitizenProfileInput
from agents.eligibility_agent import EligibilityResult
from agents.explainer_agent import ExplainerOutput
from agents.pipeline import run_pipeline
from tests.conftest import scheme_document


def _explainer(user_description, guides):
    return ExplainerOutput(
        plain_summary=f"Found {len(guides)} matching scheme(s).",
        eligible_scheme_count=len(guides),
        scheme_titles=[g.scheme_title for g in guides],
    )


def _run(description, docs, profile):
    with patch("agents.pipeline.run_retrieval_agent", return_value=docs), patch(
        "agents.pipeline.run_explainer_agent", side_effect=_explainer
    ):
        return run_pipeline(description, profile=profile)


def test_farmer_workflow_eligible_with_grounded_guide():
    profile = CitizenProfileInput(
        age=40,
        gender="Man",
        occupation="Farmer",
        area_type="Rural",
        owns_agricultural_land=True,
        has_aadhaar=True,
        has_bank_account=True,
        is_govt_employee=False,
        is_income_taxpayer=False,
        available_documents=[
            "Aadhaar Card",
            "Land ownership records",
            "Bank account details",
            "Mobile number linked to Aadhaar",
        ],
    )
    result = _run(
        "I am a 40-year-old farmer with 2 acres of cultivable land, Aadhaar and a bank account.",
        [scheme_document("pm_kisan")],
        profile,
    )
    assert result.eligible_scheme_count == 1
    eligibility = result.eligibility_results[0]
    assert eligibility.status == "POTENTIALLY_ELIGIBLE"
    assert eligibility.criteria_evidence
    assert all(ev.source_quotation for ev in eligibility.criteria_evidence)
    assert all(ev.document_name for ev in eligibility.criteria_evidence)

    guide = result.application_guides[0]
    assert guide.required_documents
    assert guide.application_steps
    assert guide.apply_url.startswith("https://")
    assert guide.verified_url is True
    assert guide.missing_documents == []


def test_multi_scheme_run_produces_conflicting_outcomes():
    profile = CitizenProfileInput(
        age=65,
        occupation="Farmer",
        owns_agricultural_land=True,
        has_aadhaar=True,
        is_govt_employee=False,
        is_income_taxpayer=False,
    )
    result = _run(
        "I am a 65-year-old farmer with cultivable land and Aadhaar.",
        [scheme_document("pm_kisan"), scheme_document("nps_atal_pension")],
        profile,
    )
    by_id = {r.scheme_id: r for r in result.eligibility_results}
    assert by_id["pm_kisan"].status == "POTENTIALLY_ELIGIBLE"
    assert by_id["nps_atal_pension"].status == "NOT_ELIGIBLE"
    assert result.eligible_scheme_count == 1
    assert [g.scheme_id for g in result.application_guides] == ["pm_kisan"]


def test_incomplete_profile_stops_at_missing_information():
    profile = CitizenProfileInput(age=40, occupation="Farmer")
    result = _run(
        "I am a 40-year-old farmer looking for support.",
        [scheme_document("pm_kisan")],
        profile,
    )
    assert result.eligible_scheme_count == 0
    assert result.application_guides == []
    eligibility = result.eligibility_results[0]
    assert eligibility.status == "NEEDS_MORE_INFORMATION"
    assert eligibility.missing_information
    assert eligibility.requires_human_review is False


def test_irrelevant_retrieval_never_produces_false_eligibility():
    profile = CitizenProfileInput(
        age=40,
        occupation="Farmer",
        owns_agricultural_land=True,
        has_aadhaar=True,
    )
    result = _run(
        "I am a farmer.",
        [scheme_document("pm_surya_ghar")],
        profile,
    )
    assert result.eligible_scheme_count == 0
    assert all(not r.eligible for r in result.eligibility_results)


def test_human_review_flag_propagates_to_pipeline_output():
    profile = CitizenProfileInput(
        age=30, area_type="Rural", has_pucca_house=False
    )
    result = _run(
        "I live in a rural village in a kutcha house.",
        [scheme_document("pmay_gramin")],
        profile,
    )
    assert result.requires_human_review is True
    assert result.eligibility_results[0].status == "REQUIRES_HUMAN_REVIEW"
    assert result.application_guides[0].human_verification_warnings


def test_all_evidence_references_present_across_e2e_run():
    profile = CitizenProfileInput(
        age=30,
        gender="Woman",
        category="SC",
        has_lpg_connection=False,
        is_bpl=True,
    )
    result = _run(
        "I am a 30-year-old woman from an SC household with no LPG connection.",
        [scheme_document("ujjwala_yojana"), scheme_document("ayushman_bharat")],
        profile,
    )
    evidences = [
        ev
        for r in result.eligibility_results
        for ev in r.criteria_evidence
    ]
    assert evidences
    for ev in evidences:
        assert ev.criterion_id
        assert ev.source_quotation.strip()
        assert ev.document_name.strip()
        assert ev.section_heading.strip()
