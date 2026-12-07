"""Citizen profile validation and missing-information detection."""
from __future__ import annotations

from backend.models import CitizenProfileInput
from agents.profile_validator import validate_and_normalize_profile


def test_preserves_unknown_fields_without_inventing_values():
    profile = validate_and_normalize_profile(
        "I am a small business owner looking for support."
    )
    assert profile.age is None
    assert profile.annual_income_inr is None
    assert profile.area_type is None
    assert profile.category is None


def test_extracts_explicit_age_income_area_and_occupation():
    profile = validate_and_normalize_profile(
        "I am a 35-year-old farmer in rural Maharashtra earning below 1 lakh per year."
    )
    assert profile.age == 35
    assert profile.area_type == "Rural"
    assert profile.occupation == "Farmer"
    assert profile.annual_income_inr == 99999


def test_extracts_monthly_income_as_annual():
    profile = validate_and_normalize_profile(
        "I earn Rs. 6,000 per month as a daily wage labourer."
    )
    assert profile.annual_income_inr == 72000


def test_extracts_category_tokens():
    assert validate_and_normalize_profile("I belong to the SC community.").category == "SC"
    assert validate_and_normalize_profile("Our family is ST.").category == "ST"
    assert validate_and_normalize_profile("I am OBC.").category == "OBC"
    assert validate_and_normalize_profile("I have EWS certificate.").category == "EWS"


def test_extracts_gender_from_description():
    assert validate_and_normalize_profile("I am a 40 year old woman.").gender == "Woman"
    assert validate_and_normalize_profile("I am a 40 year old man.").gender == "Man"


def test_extracts_education_level_for_scholarship_rules():
    class12 = validate_and_normalize_profile(
        "I passed Class 12 from a recognized board and want to study further."
    )
    assert class12.education_level == "Class 12"

    undergrad = validate_and_normalize_profile(
        "I passed Class 12 and have taken admission in B.Sc."
    )
    assert undergrad.education_level == "Undergraduate"

    postgrad = validate_and_normalize_profile(
        "I am pursuing my M.Tech postgraduate degree."
    )
    assert postgrad.education_level == "Postgraduate"


def test_structured_profile_values_take_precedence_over_description():
    profile = validate_and_normalize_profile(
        "I am a 20-year-old farmer.",
        CitizenProfileInput(age=55, occupation="Teacher"),
    )
    assert profile.age == 55
    assert profile.occupation == "Teacher"


def test_income_range_label_maps_to_representative_value():
    profile = validate_and_normalize_profile(
        "My household is BPL.",
        CitizenProfileInput(annual_income="below Rs. 1 lakh (BPL)"),
    )
    assert profile.annual_income_inr == 90000
    assert profile.is_bpl is True


def test_does_not_infer_documents_without_explicit_evidence():
    profile = validate_and_normalize_profile("I am a 33-year-old farmer.")
    assert profile.has_aadhaar is None
    assert profile.has_bank_account is None
