"""Synthetic evaluation dataset: known expected outcomes per scheme."""
from __future__ import annotations

import json

import pytest

from backend.models import CitizenProfileInput
from agents.profile_validator import validate_and_normalize_profile
from agents.rule_extractor import extract_scheme_rules
from agents.eligibility_engine import evaluate_scheme_rules
from tests.conftest import DATASET_PATH, scheme_document

with open(DATASET_PATH, encoding="utf-8") as _fh:
    _DATASET = json.load(_fh)

_CASE_IDS = [case["id"] for case in _DATASET]
_VALID_STATUSES = {
    "POTENTIALLY_ELIGIBLE",
    "NOT_ELIGIBLE",
    "NEEDS_MORE_INFORMATION",
    "REQUIRES_HUMAN_REVIEW",
}


def test_dataset_integrity():
    assert len(_DATASET) >= 15, "evaluation dataset must contain at least 15 cases"
    assert len(_CASE_IDS) == len(set(_CASE_IDS)), "case ids must be unique"
    for case in _DATASET:
        assert case["description"].strip()
        assert case["expected"], f"{case['id']} has no expected outcomes"
        for scenario, status in case["expected"].items():
            assert status in _VALID_STATUSES, f"invalid status {status}"
            from backend.scheme_catalog import get_scheme_by_id

            assert get_scheme_by_id(scenario), f"unknown scheme {scenario} in {case['id']}"


def evaluate_case(case: dict) -> dict:
    """Evaluate every expected scheme for one dataset case using real code."""
    profile = validate_and_normalize_profile(
        case["description"], CitizenProfileInput(**case["profile"])
    )
    verdicts = {}
    for scheme_id in case["expected"]:
        doc = scheme_document(scheme_id)
        rules = extract_scheme_rules(doc)
        verdicts[scheme_id] = evaluate_scheme_rules(rules, profile)
    return {"profile": profile, "verdicts": verdicts}


@pytest.mark.parametrize("case_index", range(len(_DATASET)), ids=_CASE_IDS)
def test_dataset_case_expected_status(dataset, case_index):
    case = dataset[case_index]
    result = evaluate_case(case)
    for scheme_id, expected_status in case["expected"].items():
        actual = result["verdicts"][scheme_id].status
        assert actual == expected_status, (
            f"[{case['id']}] {scheme_id}: expected {expected_status}, got {actual} "
            f"(notes={result['verdicts'][scheme_id].notes})"
        )


@pytest.mark.parametrize("case_index", range(len(_DATASET)), ids=_CASE_IDS)
def test_dataset_missing_information_detected(dataset, case_index):
    case = dataset[case_index]
    expected_fields = case.get("expected_missing_fields", [])
    if not expected_fields:
        pytest.skip("case does not expect missing information")
    result = evaluate_case(case)
    for scheme_id, expected_status in case["expected"].items():
        if expected_status != "NEEDS_MORE_INFORMATION":
            continue
        missing = set(result["verdicts"][scheme_id].missing_information)
        for field in expected_fields:
            assert field in missing, (
                f"[{case['id']}] {scheme_id}: expected field '{field}' in "
                f"missing_information, got {sorted(missing)}"
            )


@pytest.mark.parametrize("case_index", range(len(_DATASET)), ids=_CASE_IDS)
def test_dataset_evidence_references_complete(dataset, case_index):
    case = dataset[case_index]
    result = evaluate_case(case)
    for scheme_id, verdict in result["verdicts"].items():
        assert verdict.evaluations, f"[{case['id']}] {scheme_id} has no rule evidence"
        for ev in verdict.evaluations:
            assert ev.rule.rule_id, "missing rule id"
            assert ev.rule.source_document, f"missing document for {ev.rule.rule_id}"
            assert ev.rule.supporting_quotation.strip(), (
                f"missing quotation for {ev.rule.rule_id}"
            )
            assert ev.rule.section_heading.strip(), (
                f"missing section heading for {ev.rule.rule_id}"
            )
