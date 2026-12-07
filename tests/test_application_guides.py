"""Application guide correctness and document-matching safeguards."""
from __future__ import annotations

from backend.models import CitizenProfileInput
from backend.scheme_catalog import get_scheme_by_id
from agents.application_agent import _compute_missing_docs, run_application_agent
from agents.eligibility_agent import EligibilityResult


def test_generic_word_does_not_satisfy_a_different_certificate():
    missing = _compute_missing_docs(["Caste Certificate"], ["Income Certificate"])
    assert missing == ["Caste Certificate"]


def test_same_document_with_different_case_and_spacing_is_matched():
    assert _compute_missing_docs(["Aadhaar card"], ["Aadhaar Card"]) == []
    assert _compute_missing_docs(["Aadhar card"], ["Aadhaar Card"]) == []


def test_related_bank_document_is_matched_without_exact_wording():
    missing = _compute_missing_docs(
        ["Bank account details (passbook copy with IFSC code)"],
        ["Bank account details"],
    )
    assert missing == []


def test_guide_documents_and_steps_come_from_verified_catalog():
    catalog = get_scheme_by_id("pm_kisan")
    assert catalog is not None
    result = EligibilityResult(
        scheme_id="pm_kisan",
        scheme_title=catalog["title"],
        ministry=catalog["ministry"],
        eligible=True,
        confidence="high",
        status="POTENTIALLY_ELIGIBLE",
        matched_criteria=["Family must own cultivable agricultural land"],
        notes="Core criteria matched",
        raw_content=catalog["content"],
    )
    guides = run_application_agent(
        "I am a farmer.",
        [result],
        profile=CitizenProfileInput(available_documents=["Aadhaar Card"]),
    )
    assert len(guides) == 1
    guide = guides[0]
    assert guide.required_documents == catalog["required_documents"]
    assert guide.application_steps == catalog["application_steps"]
    assert guide.apply_url == catalog["official_url"]
    assert guide.verified_url is True
    assert guide.verified_helpline is True
    assert guide.missing_documents == [
        doc for doc in catalog["required_documents"] if doc != "Aadhaar card (mandatory)"
    ]
    assert guide.human_verification_warnings
