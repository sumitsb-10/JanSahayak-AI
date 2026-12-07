"""
agents/profile_validator.py
Validates and normalizes CitizenProfileInput without inventing missing values.
Supports both structured profile submissions and legacy free-text /query inputs.
"""
from __future__ import annotations

import re
from typing import Optional

from backend.models import CitizenProfileInput

_INCOME_RANGE_MAP = {
    "below rs. 1 lakh (bpl)": 90000,
    "rs. 1 lakh – rs. 2.5 lakh": 200000,
    "rs. 2.5 lakh – rs. 5 lakh": 400000,
    "rs. 5 lakh – rs. 8 lakh": 700000,
    "above rs. 8 lakh": 900000,
}


def _parse_income_inr(income_str: Optional[str], description: str) -> Optional[int]:
    if income_str:
        key = income_str.strip().lower()
        if key in _INCOME_RANGE_MAP:
            return _INCOME_RANGE_MAP[key]
        m = re.search(r"(\d+(?:\.\d+)?)\s*lakh", key)
        if m:
            return int(float(m.group(1)) * 100000)

    # Try explicit numeric mention in description
    text = description.lower()
    m_lakh = re.search(r"(?:rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*lakh", text)
    if m_lakh:
        val = int(float(m_lakh.group(1)) * 100000)
        if "below" in text or "under" in text or "less than" in text:
            return max(0, val - 1)
        return val
    m_month = re.search(r"(?:rs\.?|inr)\s*([\d,]+)\s*(?:per\s*month|/month|pm)", text)
    if m_month:
        monthly = int(m_month.group(1).replace(",", ""))
        return monthly * 12
    return None


def validate_and_normalize_profile(
    description: str,
    profile: Optional[CitizenProfileInput] = None,
) -> CitizenProfileInput:
    """
    Validate and normalize a CitizenProfileInput.
    Only fills fields explicitly present in `profile` or unambiguously stated in `description`.
    Unknown fields remain `None`.
    """
    base = profile.model_copy(deep=True) if profile else CitizenProfileInput()
    text = description.lower()

    if base.age is None:
        m_age = re.search(r"\b(\d{1,3})[\s-]*(?:year|yr)s?[\s-]*old\b", text)
        if m_age:
            age_val = int(m_age.group(1))
            if 0 <= age_val <= 120:
                base.age = age_val

    if base.gender is None:
        if any(w in text for w in ["woman", "female", "pregnant", "mother", "widow", "girl"]):
            base.gender = "Woman"
        elif re.search(r"\b(?:man|male)\b", text) or "husband" in text:
            base.gender = "Man"

    if base.education_level is None:
        education_patterns = [
            ("Postgraduate", [r"\bpost[- ]?graduate\b", r"\bm\.?(?:sc|tech|a|com|ed)\b", r"\bmasters?\b", r"\bph\.?d\b"]),
            ("Undergraduate", [r"\bundergraduate\b", r"\bb\.?(?:sc|tech|a|com|ed)\b", r"\bbachelor\b", r"\bdegree\b", r"\bgraduat"]),
            ("Class 12", [r"\bclass\s*12\b", r"\b12th\b", r"\b10\+2\b", r"\bhigher secondary\b", r"\bsenior secondary\b"]),
            ("Class 10", [r"\bclass\s*10\b", r"\b10th\b", r"\bmatric"]),
            ("Diploma", [r"\bdiploma\b", r"\biti\b", r"\bpolytechnic\b"]),
        ]
        for level, patterns in education_patterns:
            if any(re.search(pattern, text) for pattern in patterns):
                base.education_level = level
                break

    if base.area_type is None:
        if any(w in text for w in ["rural", "village", "gram panchayat"]):
            base.area_type = "Rural"
        elif any(w in text for w in ["urban", "city", "municipality", "slum"]):
            base.area_type = "Urban"

    if base.category is None:
        if re.search(r"\bsc\b", text):
            base.category = "SC"
        elif re.search(r"\bst\b", text):
            base.category = "ST"
        elif re.search(r"\bobc\b", text):
            base.category = "OBC"
        elif re.search(r"\bews\b", text):
            base.category = "EWS"

    if base.annual_income_inr is None:
        base.annual_income_inr = _parse_income_inr(base.annual_income, description)

    if base.is_bpl is None:
        if "bpl" in text or "below poverty line" in text or (
            base.annual_income and "bpl" in base.annual_income.lower()
        ):
            base.is_bpl = True

    if base.occupation is None:
        for occ in [
            "farmer", "street vendor", "vegetable vendor", "carpenter", "artisan",
            "plumber", "tailor", "student", "daily wage", "construction worker",
            "unorganised worker", "entrepreneur", "small business",
        ]:
            if occ in text:
                base.occupation = occ.title()
                break

    # Circumstance-derived boolean hints (only when explicitly stated)
    circ_text = " ".join(base.circumstances).lower() + " " + text
    if base.has_lpg_connection is None:
        if "no lpg" in circ_text or "no gas connection" in circ_text:
            base.has_lpg_connection = False
    if base.has_pucca_house is None:
        if "kutcha" in circ_text or "dilapidated" in circ_text or "homeless" in circ_text:
            base.has_pucca_house = False
    if base.owns_agricultural_land is None:
        if any(k in text for k in ["acres of land", "own land", "landholding", "cultivable"]):
            base.owns_agricultural_land = True
        elif "landless" in text:
            base.owns_agricultural_land = False
    if base.is_pregnant_or_lactating is None and ("pregnant" in circ_text or "lactating" in circ_text):
        base.is_pregnant_or_lactating = True
    if base.has_girl_child_under_10 is None and "girl child" in circ_text:
        base.has_girl_child_under_10 = True
    if base.is_govt_employee is None and "not a government employee" in text:
        base.is_govt_employee = False
    if base.is_income_taxpayer is None and "not an income taxpayer" in text:
        base.is_income_taxpayer = False

    docs_lower = {d.lower() for d in base.available_documents}
    if base.has_aadhaar is None:
        if any("aadhaar" in d for d in docs_lower) or "aadhaar" in text:
            base.has_aadhaar = True
    if base.has_bank_account is None:
        if any("bank" in d for d in docs_lower) or "bank account" in text:
            base.has_bank_account = True
    if base.has_residential_electricity_connection is None:
        if any(
            phrase in text
            for phrase in [
                "residential electricity connection",
                "residential electricity consumer",
                "residential connection",
                "domestic electricity connection",
                "electricity connection in my name",
            ]
        ):
            base.has_residential_electricity_connection = True

    return base
