"""
backend/scheme_catalog.py
Extracts structured scheme details, official URLs, categories, and sections
from the real scheme corpus in data/sample_schemes.py.
"""
from __future__ import annotations

import re
from typing import Any

from data.sample_schemes import SAMPLE_SCHEMES

_CATEGORY_MAP = {
    "pm_kisan": "Agriculture",
    "pmfby": "Agriculture",
    "ayushman_bharat": "Healthcare",
    "pm_matru_vandana": "Women & Child",
    "pmay_gramin": "Housing",
    "pm_surya_ghar": "Energy & Housing",
    "nsp_scholarship": "Education",
    "mudra_loan": "Business & Credit",
    "standup_india": "Business & Credit",
    "pm_vishwakarma": "Livelihood & Skills",
    "pm_svanidhi": "Livelihood & Skills",
    "ujjwala_yojana": "Social Welfare",
    "mgnregs": "Employment",
    "e_shram": "Employment",
    "sukanya_samriddhi": "Women & Child",
    "bbbp_pc_pndt": "Women & Child",
    "nps_atal_pension": "Pension & Savings",
    "pmvvy": "Pension & Savings",
    "pmgsy": "Rural Infrastructure",
}

_OFFICIAL_URLS = {
    "pm_kisan": "https://pmkisan.gov.in",
    "ayushman_bharat": "https://beneficiary.nha.gov.in",
    "pmay_gramin": "https://pmayg.nic.in",
    "nsp_scholarship": "https://scholarships.gov.in",
    "mudra_loan": "https://www.udyamimitra.in",
    "ujjwala_yojana": "https://www.pmuy.gov.in",
    "mgnregs": "https://nrega.nic.in",
    "sukanya_samriddhi": "https://www.indiapost.gov.in",
    "standup_india": "https://www.standupmitra.in",
    "nps_atal_pension": "https://www.npscra.nsdl.co.in",
    "pmfby": "https://pmfby.gov.in",
    "pmgsy": "https://omms.nic.in",
    "e_shram": "https://eshram.gov.in",
    "pmvvy": "https://licindia.in",
    "bbbp_pc_pndt": "https://wcd.nic.in",
    "pm_vishwakarma": "https://pmvishwakarma.gov.in",
    "pm_svanidhi": "https://pmsvanidhi.mohua.gov.in",
    "pm_surya_ghar": "https://pmsuryaghar.gov.in",
    "pm_matru_vandana": "https://pmmvy.wcd.gov.in",
}


def _extract_section_lines(content: str, heading_pattern: str) -> list[str]:
    lines = content.splitlines()
    capturing = False
    collected: list[str] = []
    for raw in lines:
        line = raw.strip()
        if re.match(heading_pattern, line, re.IGNORECASE):
            capturing = True
            continue
        if capturing:
            if re.match(r"^[A-Z][A-Za-z0-9\s/()&-]+:\s*$", line):
                break
            if line:
                cleaned = re.sub(r"^[-•\d.)]+\s*", "", line).strip()
                if cleaned:
                    collected.append(cleaned)
    return collected


def _extract_overview(content: str) -> str:
    lines = content.splitlines()
    capturing = False
    buf: list[str] = []
    for raw in lines:
        line = raw.strip()
        if re.match(r"^Overview:\s*$", line, re.IGNORECASE):
            capturing = True
            continue
        if capturing:
            if not line or re.match(r"^[A-Z][A-Za-z0-9\s/()&-]+:\s*$", line):
                if buf:
                    break
                continue
            buf.append(line)
    return " ".join(buf) if buf else content.strip().splitlines()[0]


def _extract_helpline(content: str) -> str:
    for line in content.splitlines():
        if line.strip().lower().startswith("helpline:"):
            return line.split(":", 1)[1].strip()
    return ""


def get_scheme_catalog() -> list[dict[str, Any]]:
    catalog: list[dict[str, Any]] = []
    for s in SAMPLE_SCHEMES:
        sid = s["id"]
        content = s["content"].strip()
        catalog.append(
            {
                "id": sid,
                "title": s["title"],
                "ministry": s["ministry"],
                "tags": ", ".join(s.get("tags", [])),
                "category": _CATEGORY_MAP.get(sid, "Social Welfare"),
                "jurisdiction": "Central",
                "official_url": _OFFICIAL_URLS.get(sid, "https://www.myscheme.gov.in"),
                "helpline": _extract_helpline(content),
                "overview": _extract_overview(content),
                "eligibility_criteria": _extract_section_lines(
                    content, r"^Eligibility(\s+Criteria)?(\s*\(.*\))?:\s*$"
                ),
                "required_documents": _extract_section_lines(
                    content, r"^Required\s+Documents(\s*/\s*Information)?(\s*\(.*\))?:\s*$"
                ),
                "application_steps": _extract_section_lines(
                    content, r"^(Application(\s*/\s*Enrollment)?\s+Steps|Registration\s+Steps|Steps\s+to\s+Request.*):\s*$"
                ),
                "content": content,
            }
        )
    return catalog


def get_scheme_by_id(scheme_id: str) -> dict[str, Any] | None:
    for item in get_scheme_catalog():
        if item["id"] == scheme_id:
            return item
    return None
