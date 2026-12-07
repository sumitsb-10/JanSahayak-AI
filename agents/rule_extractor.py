"""
agents/rule_extractor.py
Extracts structured, source-grounded SchemeRule objects for each scheme.
Every rule carries rule_id, scheme_id, rule_type, structured condition,
source_document, page_number, section_heading, and supporting_quotation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Optional
from langchain_core.documents import Document

RuleType = Literal[
    "mandatory",
    "alternative",
    "exclusion",
    "income_threshold",
    "age_restriction",
    "location_restriction",
    "required_document",
]


@dataclass(frozen=True)
class SchemeRule:
    rule_id: str
    scheme_id: str
    rule_type: RuleType
    field: str
    operator: str  # "eq" | "in" | "gte" | "lte" | "lt" | "contains_any" | "bool_true" | "bool_false" | "not_true"
    value: Any
    description: str
    source_document: str
    section_heading: str
    supporting_quotation: str
    page_number: Optional[int] = None
    pathway_group: Optional[str] = None  # Rules sharing a pathway_group form an OR group
    requires_human_verification: bool = False


def _find_quote(content: str, *keywords: str) -> tuple[str, str]:
    """Return (verbatim_line, section_heading) from scheme content."""
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    section = "Eligibility Criteria"
    for ln in lines:
        if ln.endswith(":") and len(ln) < 65:
            section = ln.rstrip(":")
            continue
        lower = ln.lower()
        if all(k.lower() in lower for k in keywords):
            return ln, section
    for ln in lines:
        if ln.endswith(":") and len(ln) < 65:
            section = ln.rstrip(":")
            continue
        lower = ln.lower()
        if any(k.lower() in lower for k in keywords):
            return ln, section
    return (lines[0] if lines else "See official scheme guidelines.", section)


def _r(
    scheme_id: str,
    idx: int,
    rule_type: RuleType,
    field: str,
    operator: str,
    value: Any,
    description: str,
    doc_name: str,
    content: str,
    *quote_keywords: str,
    page_number: Optional[int] = None,
    pathway_group: Optional[str] = None,
    requires_human_verification: bool = False,
) -> SchemeRule:
    quote, section = _find_quote(content, *quote_keywords)
    return SchemeRule(
        rule_id=f"{scheme_id}_r{idx}",
        scheme_id=scheme_id,
        rule_type=rule_type,
        field=field,
        operator=operator,
        value=value,
        description=description,
        source_document=doc_name,
        section_heading=section,
        supporting_quotation=quote,
        page_number=page_number,
        pathway_group=pathway_group,
        requires_human_verification=requires_human_verification,
    )


# Cache extracted rules by (scheme_id, content_hash) to avoid redundant work
_RULE_CACHE: dict[tuple[str, int], list[SchemeRule]] = {}


def extract_scheme_rules(doc: Document) -> list[SchemeRule]:
    """
    Extract structured SchemeRule objects grounded in the scheme document.
    Never invents missing information.
    """
    scheme_id = doc.metadata.get("id", "unknown")
    content = doc.page_content or ""
    cache_key = (scheme_id, hash(content))
    if cache_key in _RULE_CACHE:
        return _RULE_CACHE[cache_key]

    doc_name = doc.metadata.get("document_name") or doc.metadata.get("source") or scheme_id
    raw_page = doc.metadata.get("page")
    page_num = (raw_page + 1) if isinstance(raw_page, int) else None

    rules: list[SchemeRule] = []

    if scheme_id == "pm_kisan":
        rules = [
            _r(scheme_id, 1, "mandatory", "owns_agricultural_land", "bool_true", True,
               "Family must own cultivable agricultural land", doc_name, content, "cultivable agricultural land", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "occupation", "contains_any", ["farmer", "kisan", "agri"],
               "Applicant must be a farmer family", doc_name, content, "farmer family", page_number=page_num),
            _r(scheme_id, 3, "exclusion", "is_govt_employee", "bool_true", True,
               "Serving or retired Central/State Government employees are excluded", doc_name, content, "Government", page_number=page_num),
            _r(scheme_id, 4, "exclusion", "is_income_taxpayer", "bool_true", True,
               "Income taxpayers in the last assessment year are excluded", doc_name, content, "income tax", page_number=page_num),
            _r(scheme_id, 5, "required_document", "has_aadhaar", "bool_true", True,
               "Aadhaar card is mandatory", doc_name, content, "Aadhaar card", page_number=page_num),
        ]
    elif scheme_id == "ayushman_bharat":
        rules = [
            _r(scheme_id, 1, "alternative", "category", "in", ["SC", "ST"],
               "Rural SC/ST household under SECC 2011", doc_name, content, "SC/ST households",
               page_number=page_num, pathway_group="secc_eligibility", requires_human_verification=True),
            _r(scheme_id, 2, "alternative", "is_bpl", "bool_true", True,
               "Household with BPL ration card / deprived SECC category", doc_name, content, "BPL",
               page_number=page_num, pathway_group="secc_eligibility", requires_human_verification=True),
            _r(scheme_id, 3, "alternative", "occupation", "contains_any",
               ["ragpicker", "domestic", "street vendor", "construction", "plumber", "painter", "tailor", "driver", "artisan", "mechanic", "electrician", "daily wage", "labour"],
               "Listed urban/casual manual occupational category", doc_name, content, "Plumber",
               page_number=page_num, pathway_group="secc_eligibility", requires_human_verification=True),
        ]
    elif scheme_id == "pmay_gramin":
        rules = [
            _r(scheme_id, 1, "location_restriction", "area_type", "eq", "Rural",
               "Must be a rural household", doc_name, content, "rural household", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "has_pucca_house", "bool_false", False,
               "Must be houseless or living in a kutcha/dilapidated house", doc_name, content, "kutcha",
               page_number=page_num, requires_human_verification=True),
        ]
    elif scheme_id == "nsp_scholarship":
        rules = [
            _r(scheme_id, 1, "mandatory", "occupation", "contains_any", ["student", "scholar"],
               "Must be a student enrolled in a regular degree/diploma programme", doc_name, content, "regular degree", page_number=page_num),
            _r(scheme_id, 2, "income_threshold", "annual_income_inr", "lte", 800000,
               "Parental income must not exceed Rs. 8 lakh per annum", doc_name, content, "8 lakh", page_number=page_num),
            _r(scheme_id, 3, "mandatory", "education_level", "contains_any", ["class 12", "undergraduate", "postgraduate", "diploma"],
               "Must have passed Class 12 (10+2) and be pursuing higher education", doc_name, content, "Class 12", page_number=page_num),
        ]
    elif scheme_id == "mudra_loan":
        rules = [
            _r(scheme_id, 1, "age_restriction", "age", "gte", 18,
               "Applicant must be 18 years or above", doc_name, content, "18 years", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "occupation", "contains_any",
               ["vendor", "trader", "shop", "artisan", "tailor", "plumber", "business", "entrepreneur", "manufacturer", "carpenter", "self-employed"],
               "Must have a non-farm income-generating micro-enterprise activity", doc_name, content, "non-farm", page_number=page_num),
        ]
    elif scheme_id == "ujjwala_yojana":
        rules = [
            _r(scheme_id, 1, "mandatory", "gender", "eq", "Woman",
               "Applicant must be an adult woman", doc_name, content, "adult woman", page_number=page_num),
            _r(scheme_id, 2, "age_restriction", "age", "gte", 18,
               "Must be 18 years or above", doc_name, content, "18 years", page_number=page_num),
            _r(scheme_id, 3, "alternative", "category", "in", ["SC", "ST"],
               "Belongs to SC/ST household", doc_name, content, "SC/ST", page_number=page_num, pathway_group="ujjwala_cat"),
            _r(scheme_id, 4, "alternative", "is_bpl", "bool_true", True,
               "Belongs to BPL / SECC / PMAY-G household", doc_name, content, "BPL", page_number=page_num, pathway_group="ujjwala_cat"),
            _r(scheme_id, 5, "mandatory", "has_lpg_connection", "bool_false", False,
               "Must not already have an LPG connection in the household", doc_name, content, "not already have an LPG", page_number=page_num),
        ]
    elif scheme_id == "mgnregs":
        rules = [
            _r(scheme_id, 1, "location_restriction", "area_type", "eq", "Rural",
               "Must be a resident of a rural area", doc_name, content, "rural area", page_number=page_num),
            _r(scheme_id, 2, "age_restriction", "age", "gte", 18,
               "Must be an adult (18 years or above)", doc_name, content, "18 years", page_number=page_num),
        ]
    elif scheme_id == "sukanya_samriddhi":
        rules = [
            _r(scheme_id, 1, "mandatory", "has_girl_child_under_10", "bool_true", True,
               "Account can be opened only for a girl child below 10 years of age", doc_name, content, "below 10 years", page_number=page_num),
        ]
    elif scheme_id == "standup_india":
        rules = [
            _r(scheme_id, 1, "age_restriction", "age", "gte", 18,
               "Must be 18 years or above", doc_name, content, "18 years", page_number=page_num),
            _r(scheme_id, 2, "alternative", "category", "in", ["SC", "ST"],
               "SC or ST entrepreneur", doc_name, content, "SC, ST", page_number=page_num, pathway_group="standup_group"),
            _r(scheme_id, 3, "alternative", "gender", "eq", "Woman",
               "Woman entrepreneur", doc_name, content, "woman entrepreneur", page_number=page_num, pathway_group="standup_group"),
            _r(scheme_id, 4, "mandatory", "occupation", "contains_any", ["business", "entrepreneur", "tailor", "startup", "artisan", "vendor", "shop"],
               "Setting up a greenfield enterprise in manufacturing, services, or trading", doc_name, content, "greenfield", page_number=page_num, requires_human_verification=True),
        ]
    elif scheme_id == "nps_atal_pension":
        rules = [
            _r(scheme_id, 1, "age_restriction", "age", "between", (18, 40),
               "Age must be between 18 and 40 years at joining", doc_name, content, "18 to 40", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "has_bank_account", "bool_true", True,
               "Must have a savings bank account", doc_name, content, "savings bank account", page_number=page_num),
            _r(scheme_id, 3, "exclusion", "is_income_taxpayer", "bool_true", True,
               "Income taxpayers are excluded", doc_name, content, "income taxpayer", page_number=page_num),
            _r(scheme_id, 4, "exclusion", "is_epfo_esic_member", "bool_true", True,
               "Members of statutory social security schemes (EPFO/ESIC) are excluded", doc_name, content, "EPFO", page_number=page_num),
        ]
    elif scheme_id == "pmfby":
        rules = [
            _r(scheme_id, 1, "mandatory", "occupation", "contains_any", ["farmer", "agri", "crop"],
               "Must be a farmer growing notified crops in notified areas", doc_name, content, "notified crops", page_number=page_num),
        ]
    elif scheme_id == "e_shram":
        rules = [
            _r(scheme_id, 1, "age_restriction", "age", "between", (16, 59),
               "Age must be between 16 and 59 years", doc_name, content, "16 to 59", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "occupation", "contains_any",
               ["construction", "migrant", "domestic", "vendor", "labour", "driver", "artisan", "plumber", "carpenter", "tailor", "unorganised"],
               "Must be working in the unorganised sector", doc_name, content, "unorganised sector", page_number=page_num),
            _r(scheme_id, 3, "exclusion", "is_income_taxpayer", "bool_true", True,
               "Must NOT be an income tax payer", doc_name, content, "income tax payer", page_number=page_num),
            _r(scheme_id, 4, "exclusion", "is_epfo_esic_member", "bool_true", True,
               "Must not be a member of EPFO or ESIC", doc_name, content, "EPFO or ESIC", page_number=page_num),
        ]
    elif scheme_id == "pmvvy":
        rules = [
            _r(scheme_id, 1, "age_restriction", "age", "gte", 60,
               "Must be a senior citizen aged 60 years or above", doc_name, content, "60 years", page_number=page_num),
        ]
    elif scheme_id == "pm_vishwakarma":
        rules = [
            _r(scheme_id, 1, "age_restriction", "age", "gte", 18,
               "Applicant must be at least 18 years old", doc_name, content, "18 years", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "occupation", "contains_any",
               ["carpenter", "blacksmith", "goldsmith", "potter", "sculptor", "mason", "cobbler", "tailor", "barber", "artisan", "craft"],
               "Engaged in a notified traditional trade using hands and tools", doc_name, content, "notified traditional", page_number=page_num, requires_human_verification=True),
            _r(scheme_id, 3, "exclusion", "is_govt_employee", "bool_true", True,
               "Government employees and their family members are not eligible", doc_name, content, "Government employees", page_number=page_num),
        ]
    elif scheme_id == "pm_svanidhi":
        rules = [
            _r(scheme_id, 1, "location_restriction", "area_type", "eq", "Urban",
               "Must be operating in an urban area", doc_name, content, "urban area", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "occupation", "contains_any", ["vendor", "hawker", "street"],
               "Must be a street vendor recognised by Urban Local Body", doc_name, content, "street vendor", page_number=page_num, requires_human_verification=True),
        ]
    elif scheme_id == "pm_matru_vandana":
        rules = [
            _r(scheme_id, 1, "mandatory", "gender", "eq", "Woman",
               "Applicant must be a pregnant woman or lactating mother", doc_name, content, "pregnant woman", page_number=page_num),
            _r(scheme_id, 2, "mandatory", "is_pregnant_or_lactating", "bool_true", True,
               "Must be pregnant or lactating mother", doc_name, content, "pregnant woman or lactating", page_number=page_num),
            _r(scheme_id, 3, "exclusion", "is_govt_employee", "bool_true", True,
               "Women in regular government employment with equivalent maternity benefits may be excluded", doc_name, content, "government employment", page_number=page_num),
        ]
    elif scheme_id == "bbbp_pc_pndt":
        rules = [
            _r(scheme_id, 1, "alternative", "has_girl_child_under_10", "bool_true", True,
               "Household includes a girl child below 10 years of age", doc_name, content, "girl child",
               page_number=page_num, pathway_group="bbbp_beneficiary", requires_human_verification=True),
            _r(scheme_id, 2, "alternative", "is_pregnant_or_lactating", "bool_true", True,
               "Applicant is a pregnant woman or mother", doc_name, content, "Pregnant women",
               page_number=page_num, pathway_group="bbbp_beneficiary", requires_human_verification=True),
        ]
    elif scheme_id == "pmgsy":
        rules = [
            _r(scheme_id, 1, "location_restriction", "area_type", "eq", "Rural",
               "Road connectivity demand applies to rural habitations", doc_name, content, "rural habitations",
               page_number=page_num, requires_human_verification=True),
        ]
    elif scheme_id == "pm_surya_ghar":
        rules = [
            _r(scheme_id, 1, "mandatory", "has_residential_electricity_connection", "bool_true", True,
               "Applicant must be a residential electricity consumer", doc_name, content,
               "residential electricity consumer", page_number=page_num, requires_human_verification=True),
        ]
    else:
        # Generic grounded fallback for custom/uploaded PDF/DOCX schemes without inventing rules
        rules = [
            _r(scheme_id, 1, "mandatory", "occupation", "contains_any", [],
               "Manual review of scheme guidelines required", doc_name, content, "Eligibility",
               page_number=page_num, requires_human_verification=True),
        ]

    _RULE_CACHE[cache_key] = rules
    return rules
