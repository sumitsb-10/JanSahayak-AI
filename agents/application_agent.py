"""
agents/application_agent.py
For each eligible scheme, generates a structured application guide:
required documents + numbered step-by-step application instructions.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from agents.llm_factory import get_llm
from agents.eligibility_agent import EligibilityResult


APPLICATION_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a government scheme application guide specialist.
Given a scheme document and a citizen's situation, extract precise application guidance.

Respond with EXACTLY this JSON format (no markdown, no extra text):
{{
  "required_documents": [
    "Document 1 description",
    "Document 2 description"
  ],
  "application_steps": [
    "Step 1: ...",
    "Step 2: ...",
    "Step 3: ..."
  ],
  "apply_url": "official URL or 'Visit nearest government office'",
  "helpline": "helpline number or null",
  "estimated_time": "e.g. '2-4 weeks' or 'Instant'",
  "tips": ["Tip 1 specific to this citizen's situation", "Tip 2"]
}}

Rules:
- Extract documents and steps DIRECTLY from the scheme text - do not invent.
- Tips should be personalised to the citizen's specific situation.
- Keep steps concise but complete.
""",
    ),
    (
        "human",
        "Citizen description:\n{user_description}\n\nScheme document:\n{scheme_content}\n\nScheme title: {scheme_title}",
    ),
])


@dataclass
class ApplicationGuide:
    scheme_id: str
    scheme_title: str
    ministry: str
    required_documents: list[str] = field(default_factory=list)
    application_steps: list[str] = field(default_factory=list)
    apply_url: str = ""
    helpline: str = ""
    estimated_time: str = ""
    tips: list[str] = field(default_factory=list)
    # Carried from eligibility for downstream use
    matched_criteria: list[str] = field(default_factory=list)
    notes: str = ""
    missing_documents: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    verified_url: bool = False
    verified_helpline: bool = False
    human_verification_warnings: list[str] = field(default_factory=list)


def _parse_llm_response(raw: str) -> dict:
    import json, re
    raw = re.sub(r"```(?:json)?", "", raw).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "required_documents": ["See official scheme document"],
            "application_steps": ["Visit the official scheme portal for instructions"],
            "apply_url": "",
            "helpline": "",
            "estimated_time": "Varies",
            "tips": [],
        }


_GUIDE_CACHE: dict[str, dict] = {}


def _compute_missing_docs(required: list[str], available: list[str]) -> list[str]:
    """Return required documents that the citizen has not declared.

    Matching prefers a normalized phrase match ("Aadhaar Card" inside
    "Aadhaar card (mandatory)"). A shared generic word alone is never enough:
    an Income Certificate must not satisfy a Caste Certificate, and an Aadhaar
    card must not satisfy "Mobile number linked to Aadhaar".
    """
    generic = {
        "card", "certificate", "copy", "copies", "details", "document",
        "documents", "proof", "self", "attested", "recent", "valid", "photo",
        "photograph", "application", "form", "issued", "authority", "number",
        "the", "and", "with", "from", "code", "for", "any", "other", "name",
        "address", "mobile", "of", "or", "in", "to", "a", "an", "if", "as",
    }

    def normalize(value: str) -> str:
        text = value.lower().replace("aadhar", "aadhaar")
        text = re.sub(r"[^a-z0-9]+", " ", text)
        return " ".join(text.split())

    def content_tokens(value: str) -> set[str]:
        words = re.findall(r"[a-z0-9]+", value.lower().replace("aadhar", "aadhaar"))
        return {w for w in words if len(w) >= 3 and w not in generic}

    available_phrases: list[str] = []
    available_tokens: list[set[str]] = []
    for item in available:
        normalized = normalize(item)
        if normalized:
            available_phrases.append(normalized)
        # Split compound submissions such as "Aadhaar Card and Bank Passbook".
        for part in re.split(r"\s+(?:and|&)\s+|,|/", normalized):
            part = part.strip()
            if part and part not in available_phrases:
                available_phrases.append(part)
        available_tokens.append(content_tokens(item))

    missing: list[str] = []
    for req in required:
        req_normalized = normalize(req)
        req_tokens = content_tokens(req)
        matched = any(phrase in req_normalized for phrase in available_phrases)
        if not matched:
            matched = any(
                len(tokens) >= 2 and tokens <= req_tokens
                for tokens in available_tokens
            )
        if not matched:
            missing.append(req)
    return missing


def run_application_agent(
    user_description: str,
    eligibility_results: list[EligibilityResult],
    profile=None,
) -> list[ApplicationGuide]:
    """
    For each ELIGIBLE scheme, generate a grounded application guide
    without hardcoded sleep delays. Uses verified catalog data directly
    when available, and rate-limit-aware LLM extraction only for unseen docs.
    """
    from agents.llm_factory import invoke_with_backoff
    from backend.scheme_catalog import get_scheme_by_id

    guides: list[ApplicationGuide] = []
    eligible = [r for r in eligibility_results if r.eligible]
    available_docs = list(getattr(profile, "available_documents", []) or [])

    for result in eligible:
        cat = get_scheme_by_id(result.scheme_id)
        if cat:
            req_docs = cat.get("required_documents", [])
            steps = cat.get("application_steps", [])
            raw_url = cat.get("official_url", "")
            raw_helpline = cat.get("helpline", "")
            verified_url = bool(raw_url and raw_url.startswith("https://"))
            verified_helpline = bool(raw_helpline and any(ch.isdigit() for ch in raw_helpline))
            tips = [
                "Keep original documents and self-attested copies ready for verification.",
                "Ensure your bank account is Aadhaar-seeded for Direct Benefit Transfer (DBT).",
            ]
            est_time = "2–4 weeks (subject to official verification)"
        else:
            cache_key = f"{result.scheme_id}:{hash(result.raw_content)}"
            if cache_key in _GUIDE_CACHE:
                parsed = _GUIDE_CACHE[cache_key]
            else:
                llm = get_llm(temperature=0.1)
                chain = APPLICATION_PROMPT | llm | StrOutputParser()
                raw_response = invoke_with_backoff(
                    lambda: chain.invoke({
                        "user_description": user_description,
                        "scheme_content": result.raw_content,
                        "scheme_title": result.scheme_title,
                    })
                )
                parsed = _parse_llm_response(raw_response)
                _GUIDE_CACHE[cache_key] = parsed

            req_docs = parsed.get("required_documents", [])
            steps = parsed.get("application_steps", [])
            raw_url = (parsed.get("apply_url") or "").strip()
            verified_url = raw_url.startswith("http") and raw_url in (result.raw_content or "")
            if not verified_url:
                raw_url = ""
            raw_helpline = str(parsed.get("helpline") or "").strip()
            verified_helpline = bool(raw_helpline and raw_helpline in (result.raw_content or ""))
            if not verified_helpline:
                raw_helpline = ""
            tips = parsed.get("tips", [])
            est_time = parsed.get("estimated_time", "Varies")

        warnings = [
            "Final eligibility and document authenticity are verified only by the official portal or designated officer (CSC / Gram Panchayat / Bank).",
            "Do not share Aadhaar OTPs or pay unauthorised intermediaries.",
        ]
        if result.requires_human_review:
            warnings.insert(0, "This scheme requires field or survey verification by a local authority before final approval.")

        guide = ApplicationGuide(
            scheme_id=result.scheme_id,
            scheme_title=result.scheme_title,
            ministry=result.ministry,
            required_documents=req_docs,
            missing_documents=_compute_missing_docs(req_docs, available_docs),
            missing_information=list(result.missing_information),
            application_steps=steps,
            apply_url=raw_url,
            verified_url=verified_url,
            helpline=raw_helpline,
            verified_helpline=verified_helpline,
            estimated_time=est_time,
            tips=tips,
            human_verification_warnings=warnings,
            matched_criteria=result.matched_criteria,
            notes=result.notes,
        )
        guides.append(guide)

    print(f"[ApplicationAgent] Generated grounded guides for {len(guides)} eligible schemes.")
    return guides
