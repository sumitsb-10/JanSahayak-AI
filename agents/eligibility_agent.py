"""
agents/eligibility_agent.py
Evaluates the user's details against each retrieved scheme's eligibility
criteria and returns a structured verdict for each scheme.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from langchain_core.documents import Document
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.llm_factory import get_llm


ELIGIBILITY_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a strict government scheme eligibility officer.
Given a citizen's description and a scheme's document excerpt, determine eligibility.

Respond with EXACTLY this JSON format (no markdown, no extra text):
{{
  "eligible": true or false,
  "confidence": "high" or "medium" or "low",
  "matched_criteria": ["criterion 1", "criterion 2"],
  "disqualifiers": ["reason 1 if not eligible"],
  "notes": "one sentence explanation"
}}

Rules:
- Set eligible=true only if the citizen clearly meets the core criteria.
- Set eligible=false if any hard exclusion applies.
- Set confidence=low if key information is missing from the description.
- matched_criteria: list the specific criteria the citizen meets.
- disqualifiers: list reasons for ineligibility (empty list if eligible).
""",
    ),
    (
        "human",
        "Citizen description:\n{user_description}\n\nScheme document:\n{scheme_content}\n\nScheme title: {scheme_title}",
    ),
])


@dataclass
class CriterionEvidence:
    criterion_id: str
    citizen_info: str
    scheme_requirement: str
    status: str  # "matched" | "unmatched" | "needs_info"
    source_quotation: str
    document_name: str
    page_number: int | None = None
    section_heading: str = "Eligibility Criteria"


@dataclass
class EligibilityResult:
    scheme_id: str
    scheme_title: str
    ministry: str
    eligible: bool
    confidence: str  # "high" | "medium" | "low"
    matched_criteria: list[str] = field(default_factory=list)
    disqualifiers: list[str] = field(default_factory=list)
    notes: str = ""
    raw_content: str = ""  # full scheme text, passed downstream
    status: str = "NEEDS_MORE_INFORMATION"
    needs_more_info: bool = False
    requires_human_review: bool = False
    missing_information: list[str] = field(default_factory=list)
    data_completeness: int = 100
    official_url: str = ""
    document_name: str = ""
    criteria_evidence: list[CriterionEvidence] = field(default_factory=list)


def _parse_llm_response(raw: str) -> dict:
    """Parse JSON from LLM response, with fallback."""
    import json
    import re

    # Strip markdown code fences if present
    raw = re.sub(r"```(?:json)?", "", raw).strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: return a conservative default
        return {
            "eligible": False,
            "confidence": "low",
            "matched_criteria": [],
            "disqualifiers": ["Could not parse eligibility response"],
            "notes": raw[:200],
        }


def _find_best_quotation(content: str, needle: str) -> tuple[str, str]:
    """Find the most relevant verbatim line from the scheme document."""
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    current_section = "Eligibility Criteria"
    best_line = ""
    best_section = current_section
    best_score = 0
    tokens = {t.lower() for t in needle.split() if len(t) > 3}
    for ln in lines:
        if ln.endswith(":") and len(ln) < 60:
            current_section = ln.rstrip(":")
            continue
        lower_ln = ln.lower()
        score = sum(1 for t in tokens if t in lower_ln)
        if score > best_score:
            best_score = score
            best_line = ln
            best_section = current_section
    if not best_line and lines:
        best_line = lines[0]
    return best_line, best_section


def _build_criteria_evidence(
    scheme_id: str,
    scheme_title: str,
    doc: Document,
    user_description: str,
    matched: list[str],
    disqualifiers: list[str],
    confidence: str,
) -> list[CriterionEvidence]:
    doc_name = doc.metadata.get("document_name") or doc.metadata.get("source") or scheme_title
    page_num = doc.metadata.get("page")
    if isinstance(page_num, int):
        page_num = page_num + 1  # 1-based display
    else:
        page_num = None
    content = doc.page_content or ""
    evidence: list[CriterionEvidence] = []
    short_citizen = user_description.strip()[:160] + ("..." if len(user_description.strip()) > 160 else "")

    for idx, crit in enumerate(matched):
        quote, section = _find_best_quotation(content, crit)
        evidence.append(
            CriterionEvidence(
                criterion_id=f"{scheme_id}_m_{idx}",
                citizen_info=short_citizen,
                scheme_requirement=crit,
                status="matched",
                source_quotation=quote,
                document_name=doc_name,
                page_number=page_num,
                section_heading=section,
            )
        )
    for idx, disq in enumerate(disqualifiers):
        quote, section = _find_best_quotation(content, disq)
        status = "needs_info" if confidence == "low" else "unmatched"
        evidence.append(
            CriterionEvidence(
                criterion_id=f"{scheme_id}_d_{idx}",
                citizen_info=short_citizen,
                scheme_requirement=disq,
                status=status,
                source_quotation=quote,
                document_name=doc_name,
                page_number=page_num,
                section_heading=section,
            )
        )
    return evidence


def run_eligibility_agent(
    user_description: str,
    retrieved_docs: list[Document],
    profile=None,
) -> list[EligibilityResult]:
    """
    Deterministically evaluate each retrieved scheme against the validated
    CitizenProfileInput using extracted SchemeRules.
    The LLM does NOT make the final eligibility decision.
    """
    from agents.profile_validator import validate_and_normalize_profile
    from agents.rule_extractor import extract_scheme_rules
    from agents.eligibility_engine import evaluate_scheme_rules

    normalized_profile = validate_and_normalize_profile(user_description, profile)
    results: list[EligibilityResult] = []

    for doc in retrieved_docs:
        scheme_title = doc.metadata.get("title", "Unknown Scheme")
        scheme_id = doc.metadata.get("id", "unknown")
        ministry = doc.metadata.get("ministry", "")
        official_url = doc.metadata.get("official_url", "")
        document_name = doc.metadata.get("document_name") or doc.metadata.get("source") or scheme_title

        rules = extract_scheme_rules(doc)
        verdict = evaluate_scheme_rules(rules, normalized_profile)

        evidence: list[CriterionEvidence] = []
        for ev in verdict.evaluations:
            ev_status = (
                "matched"
                if ev.outcome == "pass"
                else "needs_info"
                if ev.outcome == "unknown"
                else "unmatched"
            )
            evidence.append(
                CriterionEvidence(
                    criterion_id=ev.rule.rule_id,
                    citizen_info=f"{ev.rule.field}: {ev.citizen_value}",
                    scheme_requirement=ev.rule.description,
                    status=ev_status,
                    source_quotation=ev.rule.supporting_quotation,
                    document_name=ev.rule.source_document,
                    page_number=ev.rule.page_number,
                    section_heading=ev.rule.section_heading,
                )
            )

        result = EligibilityResult(
            scheme_id=scheme_id,
            scheme_title=scheme_title,
            ministry=ministry,
            eligible=verdict.eligible,
            confidence=verdict.confidence,
            matched_criteria=verdict.matched_criteria,
            disqualifiers=verdict.disqualifiers,
            notes=verdict.notes,
            raw_content=doc.page_content,
            status=verdict.status,
            needs_more_info=(verdict.status == "NEEDS_MORE_INFORMATION"),
            requires_human_review=verdict.requires_human_review,
            missing_information=verdict.missing_information,
            data_completeness=verdict.data_completeness,
            official_url=official_url,
            document_name=document_name,
            criteria_evidence=evidence,
        )
        results.append(result)

    confidence_order = {"high": 0, "medium": 1, "low": 2}
    results.sort(
        key=lambda r: (not r.eligible, confidence_order.get(r.confidence, 3))
    )

    eligible_count = sum(1 for r in results if r.eligible)
    print(f"[EligibilityAgent] {eligible_count}/{len(results)} schemes passed deterministic eligibility.")
    return results
