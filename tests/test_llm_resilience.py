"""Mocked-LLM resilience: malformed output, unsupported claims, provenance."""
from __future__ import annotations

from unittest.mock import patch

from langchain_core.runnables import RunnableLambda

from backend.models import CitizenProfileInput
from agents.eligibility_agent import (
    EligibilityResult,
    CriterionEvidence,
    _parse_llm_response as parse_eligibility_json,
    run_eligibility_agent,
)
from agents.application_agent import (
    _parse_llm_response as parse_application_json,
)
from agents.rule_extractor import extract_scheme_rules
from agents.pipeline import node_verify_evidence
from data.sample_schemes import SAMPLE_SCHEMES
from tests.conftest import scheme_document


def test_malformed_eligibility_json_falls_back_conservatively():
    parsed = parse_eligibility_json("I think they are eligible, probably.")
    assert parsed["eligible"] is False
    assert parsed["confidence"] == "low"
    assert parsed["disqualifiers"]


def test_malformed_application_json_returns_safe_fallback():
    parsed = parse_application_json("```json\n{not valid json}\n```")
    assert parsed["required_documents"]
    assert parsed["application_steps"]
    assert parsed["apply_url"] == ""


def test_llm_claim_cannot_override_deterministic_exclusion():
    """A model asserting eligibility must not be consulted for the verdict."""
    fabricated_claim = RunnableLambda(
        lambda _: '{"eligible": true, "confidence": "high", "matched_criteria": ["all"], "disqualifiers": [], "notes": "eligible"}'
    )
    profile = CitizenProfileInput(
        occupation="Farmer",
        owns_agricultural_land=True,
        has_aadhaar=True,
        is_govt_employee=True,
        is_income_taxpayer=False,
    )
    with patch("agents.eligibility_agent.get_llm", return_value=fabricated_claim):
        results = run_eligibility_agent(
            "I am a farmer and a government employee.",
            [scheme_document("pm_kisan")],
            profile=profile,
        )
    assert len(results) == 1
    assert results[0].eligible is False
    assert results[0].status == "NOT_ELIGIBLE"


def test_llm_is_never_called_for_eligibility():
    with patch(
        "agents.eligibility_agent.get_llm",
        side_effect=AssertionError("eligibility must not call the LLM"),
    ):
        results = run_eligibility_agent(
            "I am a farmer.",
            [scheme_document("pm_kisan")],
            profile=CitizenProfileInput(occupation="Farmer"),
        )
    assert results


def test_missing_source_metadata_is_backfilled_by_verification_stage():
    result = EligibilityResult(
        scheme_id="pm_kisan",
        scheme_title="PM-KISAN",
        ministry="Agriculture",
        eligible=True,
        confidence="high",
        document_name="PM-KISAN Guidelines",
        criteria_evidence=[
            CriterionEvidence(
                criterion_id="pm_kisan_r1",
                citizen_info="occupation: Farmer",
                scheme_requirement="Must be a farmer",
                status="matched",
                source_quotation="",
                document_name="",
            )
        ],
    )
    state = {"eligibility_results": [result]}
    updated = node_verify_evidence(state)
    evidence = updated["eligibility_results"][0].criteria_evidence[0]
    assert evidence.source_quotation.strip()
    assert evidence.document_name.strip()


def test_every_extracted_rule_has_complete_source_metadata():
    total = 0
    for scheme in SAMPLE_SCHEMES:
        rules = extract_scheme_rules(scheme_document(scheme["id"]))
        assert rules, f"{scheme['id']} produced no rules"
        for rule_obj in rules:
            total += 1
            assert rule_obj.rule_id
            assert rule_obj.scheme_id == scheme["id"]
            assert rule_obj.source_document.strip()
            assert rule_obj.section_heading.strip()
            assert rule_obj.supporting_quotation.strip()
            assert rule_obj.description.strip()
    assert total >= 30


def test_fabricated_llm_url_and_helpline_are_discarded():
    from agents.application_agent import run_application_agent

    fake_json = (
        '{"required_documents": ["Aadhaar"], "application_steps": ["Step 1: Apply online"], '
        '"apply_url": "https://totally-fabricated.example/apply", '
        '"helpline": "9999999999", "estimated_time": "Instant", "tips": []}'
    )
    ineligible_but_forced = EligibilityResult(
        scheme_id="uploaded_scheme",
        scheme_title="Uploaded Scheme",
        ministry="Test Ministry",
        eligible=True,
        confidence="high",
        raw_content="Uploaded scheme guidelines without any URL or phone number.",
        matched_criteria=["Uploaded document matched"],
        notes="Matched",
    )
    with patch("agents.application_agent.get_llm", return_value=RunnableLambda(lambda _: fake_json)):
        guides = run_application_agent(
            "I need help.",
            [ineligible_but_forced],
            profile=CitizenProfileInput(),
        )
    assert len(guides) == 1
    assert guides[0].verified_url is False
    assert guides[0].apply_url == ""
    assert guides[0].verified_helpline is False
    assert guides[0].helpline == ""
