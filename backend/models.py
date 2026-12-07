"""
backend/models.py
Pydantic request/response models for the JanSahayak AI FastAPI API.
"""
from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

EligibilityStatus = Literal[
    "POTENTIALLY_ELIGIBLE",
    "NOT_ELIGIBLE",
    "NEEDS_MORE_INFORMATION",
    "REQUIRES_HUMAN_REVIEW",
]


class CitizenProfileInput(BaseModel):
    """Validated citizen profile supporting missing/unknown values without sensitive PII."""
    full_name: Optional[str] = Field(default=None, max_length=120)
    age: Optional[int] = Field(default=None, ge=0, le=120)
    gender: Optional[str] = Field(default=None, max_length=32)
    category: Optional[str] = Field(default=None, max_length=32)
    state: Optional[str] = Field(default=None, max_length=64)
    area_type: Optional[str] = Field(default=None, max_length=32)  # Rural / Urban
    household_size: Optional[int] = Field(default=None, ge=1, le=30)
    occupation: Optional[str] = Field(default=None, max_length=120)
    annual_income: Optional[str] = Field(default=None, max_length=120)
    annual_income_inr: Optional[int] = Field(default=None, ge=0)
    education_level: Optional[str] = Field(default=None, max_length=120)
    is_bpl: Optional[bool] = None
    owns_agricultural_land: Optional[bool] = None
    has_lpg_connection: Optional[bool] = None
    has_pucca_house: Optional[bool] = None
    is_income_taxpayer: Optional[bool] = None
    is_govt_employee: Optional[bool] = None
    is_epfo_esic_member: Optional[bool] = None
    has_girl_child_under_10: Optional[bool] = None
    is_pregnant_or_lactating: Optional[bool] = None
    has_aadhaar: Optional[bool] = None
    has_bank_account: Optional[bool] = None
    has_residential_electricity_connection: Optional[bool] = None
    available_documents: list[str] = Field(default_factory=list)
    circumstances: list[str] = Field(default_factory=list)


class QueryRequest(BaseModel):
    description: str = Field(
        ...,
        min_length=10,
        max_length=4000,
        description="Citizen's plain-language description of their situation",
        examples=[
            "I am a 35-year-old farmer with 2 acres of land in rural Maharashtra. My family income is below 1 lakh per year. I have an Aadhaar card and a bank account."
        ],
    )
    profile: Optional[CitizenProfileInput] = None
    save_case: bool = False
    case_title: Optional[str] = Field(default=None, max_length=200)


class CriterionEvidenceResponse(BaseModel):
    criterion_id: str
    citizen_info: str
    scheme_requirement: str
    status: str  # "matched" | "unmatched" | "needs_info"
    source_quotation: str
    document_name: str
    page_number: Optional[int] = None
    section_heading: str = "Eligibility Criteria"


class EligibilityResultResponse(BaseModel):
    scheme_id: str
    scheme_title: str
    ministry: str
    status: EligibilityStatus = "NEEDS_MORE_INFORMATION"
    eligible: bool
    confidence: str
    matched_criteria: list[str]
    disqualifiers: list[str]
    notes: str
    needs_more_info: bool = False
    requires_human_review: bool = False
    missing_information: list[str] = Field(default_factory=list)
    data_completeness: int = 100
    official_url: str = ""
    document_name: str = ""
    criteria_evidence: list[CriterionEvidenceResponse] = Field(default_factory=list)


class ApplicationGuideResponse(BaseModel):
    scheme_id: str
    scheme_title: str
    ministry: str
    required_documents: list[str]
    missing_documents: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    application_steps: list[str]
    apply_url: str
    verified_url: bool = False
    helpline: str
    verified_helpline: bool = False
    estimated_time: str
    tips: list[str]
    human_verification_warnings: list[str] = Field(default_factory=list)
    matched_criteria: list[str]
    notes: str


class NavigatorResponse(BaseModel):
    plain_summary: str
    eligible_scheme_count: int
    scheme_titles: list[str]
    application_guides: list[ApplicationGuideResponse]
    eligibility_results: list[EligibilityResultResponse]
    case_id: Optional[str] = None
    requires_human_review: bool = False


class HealthResponse(BaseModel):
    status: str
    version: str
    indexed_schemes: Optional[int] = None


class CaseCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    status: str = "completed"
    description: str = Field(..., min_length=10, max_length=4000)
    citizen_profile: Optional[dict[str, Any]] = None
    result: dict[str, Any]


class CaseSummaryResponse(BaseModel):
    id: str
    created_at: str
    updated_at: str
    title: str
    status: str
    description: str
    citizen_profile: Optional[dict[str, Any]] = None
    eligible_scheme_count: int


class CaseDetailResponse(CaseSummaryResponse):
    result: dict[str, Any]
