"""Deterministic eligibility rule engine: boundaries, alternatives, exclusions."""
from __future__ import annotations

from backend.models import CitizenProfileInput
from agents.rule_extractor import SchemeRule, extract_scheme_rules
from agents.eligibility_engine import evaluate_scheme_rules
from tests.conftest import scheme_document


def rule(
    *,
    rule_id: str,
    rule_type: str,
    field: str,
    operator: str,
    value,
    description: str,
    pathway_group=None,
    requires_human_verification=False,
) -> SchemeRule:
    return SchemeRule(
        rule_id=rule_id,
        scheme_id="synthetic",
        rule_type=rule_type,
        field=field,
        operator=operator,
        value=value,
        description=description,
        source_document="Synthetic Rule Document",
        section_heading="Eligibility Criteria",
        supporting_quotation="Synthetic verbatim eligibility line.",
        pathway_group=pathway_group,
        requires_human_verification=requires_human_verification,
    )


def test_unknown_values_never_produce_eligible():
    doc = scheme_document("pm_kisan")
    verdict = evaluate_scheme_rules(extract_scheme_rules(doc), CitizenProfileInput())
    assert verdict.eligible is False
    assert verdict.status == "NEEDS_MORE_INFORMATION"
    assert verdict.data_completeness < 100


def test_missing_required_document_is_missing_information_not_hard_fail():
    doc = scheme_document("pm_kisan")
    profile = CitizenProfileInput(
        occupation="Farmer",
        owns_agricultural_land=True,
        has_aadhaar=False,
        is_govt_employee=False,
        is_income_taxpayer=False,
    )
    verdict = evaluate_scheme_rules(extract_scheme_rules(doc), profile)
    assert verdict.eligible is False
    assert verdict.status == "NEEDS_MORE_INFORMATION"
    assert "has_aadhaar" in verdict.missing_information


def test_income_threshold_equality_passes_and_above_fails():
    rules = extract_scheme_rules(scheme_document("nsp_scholarship"))
    at_limit = CitizenProfileInput(
        occupation="Student", annual_income_inr=800000, education_level="Undergraduate"
    )
    above = CitizenProfileInput(
        occupation="Student", annual_income_inr=800001, education_level="Undergraduate"
    )
    assert evaluate_scheme_rules(rules, at_limit).status == "POTENTIALLY_ELIGIBLE"
    assert evaluate_scheme_rules(rules, above).status == "NOT_ELIGIBLE"


def test_age_lower_boundary_is_inclusive():
    rules = extract_scheme_rules(scheme_document("mudra_loan"))
    assert evaluate_scheme_rules(
        rules, CitizenProfileInput(age=18, occupation="Street Vendor")
    ).status == "POTENTIALLY_ELIGIBLE"
    assert evaluate_scheme_rules(
        rules, CitizenProfileInput(age=17, occupation="Street Vendor")
    ).status == "NOT_ELIGIBLE"


def test_age_upper_boundary_is_inclusive():
    rules = extract_scheme_rules(scheme_document("nps_atal_pension"))
    base = dict(has_bank_account=True, is_income_taxpayer=False, is_epfo_esic_member=False)
    assert evaluate_scheme_rules(
        rules, CitizenProfileInput(age=40, **base)
    ).status == "POTENTIALLY_ELIGIBLE"
    assert evaluate_scheme_rules(
        rules, CitizenProfileInput(age=41, **base)
    ).status == "NOT_ELIGIBLE"


def test_or_pathway_passes_when_one_alternative_matches():
    rules = extract_scheme_rules(scheme_document("standup_india"))
    profile = CitizenProfileInput(
        age=28, gender="Woman", category="General", occupation="Tailor entrepreneur"
    )
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.eligible is True
    assert verdict.status == "REQUIRES_HUMAN_REVIEW"
    assert verdict.requires_human_review is True


def test_or_pathway_fails_only_when_all_alternatives_fail():
    rules = extract_scheme_rules(scheme_document("ujjwala_yojana"))
    profile = CitizenProfileInput(
        age=25, gender="Woman", category="General", is_bpl=False, has_lpg_connection=False
    )
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.eligible is False
    assert verdict.status == "NOT_ELIGIBLE"
    assert any("alternative pathway" in d for d in verdict.disqualifiers)


def test_bool_true_exclusion_overrides_satisfied_criteria():
    rules = extract_scheme_rules(scheme_document("pm_kisan"))
    profile = CitizenProfileInput(
        occupation="Farmer",
        owns_agricultural_land=True,
        has_aadhaar=True,
        is_govt_employee=True,
        is_income_taxpayer=False,
    )
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.status == "NOT_ELIGIBLE"
    assert any("Government" in d for d in verdict.disqualifiers)


def test_eq_exclusion_is_evaluated_not_skipped_as_unknown():
    rules = [
        rule(
            rule_id="r1",
            rule_type="exclusion",
            field="category",
            operator="eq",
            value="Creamy Layer",
            description="Creamy layer candidates are excluded",
        ),
        rule(
            rule_id="r2",
            rule_type="mandatory",
            field="occupation",
            operator="contains_any",
            value=["student"],
            description="Must be a student",
        ),
    ]
    profile = CitizenProfileInput(occupation="Student", category="Creamy Layer")
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.status == "NOT_ELIGIBLE"
    assert verdict.disqualifiers


def test_contains_any_exclusion_is_evaluated():
    rules = [
        rule(
            rule_id="r1",
            rule_type="exclusion",
            field="occupation",
            operator="contains_any",
            value=["doctor", "engineer", "lawyer"],
            description="Professionals are excluded",
        )
    ]
    verdict = evaluate_scheme_rules(
        rules, CitizenProfileInput(occupation="Civil Engineer")
    )
    assert verdict.status == "NOT_ELIGIBLE"


def test_data_completeness_counts_or_group_as_one_criterion_unit():
    rules = extract_scheme_rules(scheme_document("ujjwala_yojana"))
    # gender, age, LPG known; SC/ST + BPL alternative group unknown (one unit)
    profile = CitizenProfileInput(
        age=30, gender="Woman", has_lpg_connection=False
    )
    verdict = evaluate_scheme_rules(rules, profile)
    assert verdict.status == "NEEDS_MORE_INFORMATION"
    assert verdict.data_completeness == 75


def test_human_verification_required_rule_flags_review():
    rules = [
        rule(
            rule_id="r1",
            rule_type="mandatory",
            field="occupation",
            operator="contains_any",
            value=["artisan"],
            description="Must be a traditional artisan",
            requires_human_verification=True,
        )
    ]
    verdict = evaluate_scheme_rules(
        rules, CitizenProfileInput(occupation="Artisan")
    )
    assert verdict.status == "REQUIRES_HUMAN_REVIEW"
    assert verdict.eligible is True
    assert verdict.requires_human_review is True
