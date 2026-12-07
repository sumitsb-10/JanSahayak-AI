"""
agents/eligibility_engine.py
Deterministic Python rule-evaluation engine.
The LLM NEVER makes the final eligibility decision.

Statuses:
- POTENTIALLY_ELIGIBLE
- NOT_ELIGIBLE
- NEEDS_MORE_INFORMATION
- REQUIRES_HUMAN_REVIEW
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from backend.models import CitizenProfileInput, EligibilityStatus
from agents.rule_extractor import SchemeRule

RuleOutcome = Literal["pass", "fail", "unknown"]


@dataclass
class RuleEvaluation:
    rule: SchemeRule
    outcome: RuleOutcome
    citizen_value: Any
    reason: str


@dataclass
class DeterministicVerdict:
    status: EligibilityStatus
    eligible: bool
    confidence: str  # "high" | "medium" | "low"
    matched_criteria: list[str] = field(default_factory=list)
    disqualifiers: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    requires_human_review: bool = False
    data_completeness: int = 100
    notes: str = ""
    evaluations: list[RuleEvaluation] = field(default_factory=list)


def _eval_single_rule(rule: SchemeRule, profile: CitizenProfileInput) -> RuleEvaluation:
    val = getattr(profile, rule.field, None)

    # Empty list or empty string counts as unknown
    if val is None or (isinstance(val, str) and not val.strip()):
        return RuleEvaluation(
            rule=rule,
            outcome="unknown",
            citizen_value="Not provided",
            reason=f"Missing citizen field '{rule.field}' for: {rule.description}",
        )

    op = rule.operator
    target = rule.value

    if rule.rule_type == "exclusion":
        # An exclusion is triggered when its condition evaluates True.
        if op == "bool_true":
            triggered = val is True
        elif op == "bool_false":
            triggered = val is False
        elif op == "eq":
            triggered = str(val).strip().lower() == str(target).strip().lower()
        elif op == "in":
            triggered = str(val).strip().lower() in [
                str(x).strip().lower() for x in target
            ]
        elif op == "contains_any":
            if not target:
                return RuleEvaluation(rule, "unknown", val, rule.description)
            text = str(val).lower()
            triggered = any(str(tok).lower() in text for tok in target)
        elif op in {"gte", "lte", "lt", "between"}:
            try:
                numeric = float(val)
                if op == "gte":
                    triggered = numeric >= float(target)
                elif op == "lte":
                    triggered = numeric <= float(target)
                elif op == "lt":
                    triggered = numeric < float(target)
                else:
                    low, high = target
                    triggered = float(low) <= numeric <= float(high)
            except (TypeError, ValueError):
                return RuleEvaluation(rule, "unknown", val, rule.description)
        else:
            return RuleEvaluation(rule, "unknown", val, rule.description)

        if triggered:
            return RuleEvaluation(rule, "fail", val, f"Excluded: {rule.description}")
        return RuleEvaluation(rule, "pass", val, f"Not excluded: {rule.description}")

    if op == "bool_true":
        passed = val is True
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Does not meet: {rule.description}",
        )

    if op == "bool_false":
        passed = val is False
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Does not meet: {rule.description}",
        )

    if op == "eq":
        passed = str(val).strip().lower() == str(target).strip().lower()
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Requires {target}, got {val}",
        )

    if op == "in":
        allowed = [str(x).strip().lower() for x in target]
        passed = str(val).strip().lower() in allowed
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Requires one of {target}, got {val}",
        )

    if op == "gte":
        passed = float(val) >= float(target)
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Requires >= {target}, got {val}",
        )

    if op == "lte":
        passed = float(val) <= float(target)
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Requires <= {target}, got {val}",
        )

    if op == "lt":
        passed = float(val) < float(target)
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Requires < {target}, got {val}",
        )

    if op == "between":
        low, high = target
        passed = float(low) <= float(val) <= float(high)
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"Requires {low}–{high}, got {val}",
        )

    if op == "contains_any":
        if not target:
            return RuleEvaluation(rule, "unknown", val, rule.description)
        text = str(val).lower()
        passed = any(str(tok).lower() in text for tok in target)
        return RuleEvaluation(
            rule,
            "pass" if passed else "fail",
            val,
            rule.description if passed else f"'{val}' does not match {rule.description}",
        )

    return RuleEvaluation(rule, "unknown", val, rule.description)


def evaluate_scheme_rules(
    rules: list[SchemeRule],
    profile: CitizenProfileInput,
) -> DeterministicVerdict:
    """
    Deterministically evaluate all rules (mandatory, OR pathway groups, exclusions)
    against the validated CitizenProfileInput.
    Unknown values never count as eligible.
    """
    if not rules:
        return DeterministicVerdict(
            status="REQUIRES_HUMAN_REVIEW",
            eligible=False,
            confidence="low",
            requires_human_review=True,
            data_completeness=50,
            notes="No structured rules extracted; requires human officer review.",
        )

    evaluations = [_eval_single_rule(r, profile) for r in rules]

    matched: list[str] = []
    disqualifiers: list[str] = []
    missing_info: list[str] = []
    human_review_needed = False

    # 1. Check exclusions first
    for ev in evaluations:
        if ev.rule.rule_type == "exclusion":
            if ev.outcome == "fail":
                disqualifiers.append(ev.reason)
            elif ev.outcome == "pass":
                matched.append(ev.rule.description)
            else:
                # Unknown exclusion status requires human verification if other rules pass
                human_review_needed = True

    # 2. Separate non-exclusion rules into standalone (AND) vs pathway_group (OR)
    standalone = [
        ev for ev in evaluations
        if ev.rule.rule_type != "exclusion" and ev.rule.pathway_group is None
    ]
    pathway_groups: dict[str, list[RuleEvaluation]] = {}
    for ev in evaluations:
        if ev.rule.rule_type != "exclusion" and ev.rule.pathway_group:
            pathway_groups.setdefault(ev.rule.pathway_group, []).append(ev)

    hard_fail = len(disqualifiers) > 0
    has_unknown = False
    standalone_unknown_units = 0

    for ev in standalone:
        if ev.outcome == "pass":
            matched.append(ev.rule.description)
            if ev.rule.requires_human_verification:
                human_review_needed = True
        elif ev.outcome == "fail":
            if ev.rule.rule_type == "required_document":
                missing_info.append(ev.rule.field)
                has_unknown = True
            else:
                hard_fail = True
                disqualifiers.append(ev.reason)
        else:
            has_unknown = True
            missing_info.append(ev.rule.field)
            standalone_unknown_units += 1

    # Evaluate OR pathway groups: pass if >= 1 rule in group passes
    group_unknown_units = 0
    for group_name, group_evs in pathway_groups.items():
        passed_in_group = [e for e in group_evs if e.outcome == "pass"]
        unknown_in_group = [e for e in group_evs if e.outcome == "unknown"]
        if passed_in_group:
            for e in passed_in_group:
                matched.append(e.rule.description)
                if e.rule.requires_human_verification:
                    human_review_needed = True
        elif unknown_in_group:
            has_unknown = True
            group_unknown_units += 1
            for e in unknown_in_group:
                missing_info.append(e.rule.field)
        else:
            hard_fail = True
            disqualifiers.append(
                f"Did not meet any alternative pathway in {group_name}"
            )

    # Compute data completeness: one AND rule or one OR group = one criterion unit.
    non_excl_total = len(standalone) + len(pathway_groups)
    unknown_units = standalone_unknown_units + group_unknown_units
    completeness = int(round(((non_excl_total - unknown_units) / max(1, non_excl_total)) * 100))

    # Determine final deterministic status
    if hard_fail:
        status: EligibilityStatus = "NOT_ELIGIBLE"
        eligible = False
        confidence = "high" if not has_unknown else "medium"
        notes = "; ".join(disqualifiers[:2])
    elif has_unknown:
        status = "NEEDS_MORE_INFORMATION"
        eligible = False  # Unknown NEVER counts as eligible
        confidence = "low"
        unique_missing = sorted(set(missing_info))
        notes = f"Additional information needed: {', '.join(unique_missing)}."
    elif human_review_needed:
        status = "REQUIRES_HUMAN_REVIEW"
        eligible = True
        confidence = "medium"
        notes = "Core criteria matched, but field/document verification by an officer or portal is required."
    else:
        status = "POTENTIALLY_ELIGIBLE"
        eligible = True
        confidence = "high"
        notes = "All evaluated core criteria matched based on provided profile."

    return DeterministicVerdict(
        status=status,
        eligible=eligible,
        confidence=confidence,
        matched_criteria=matched,
        disqualifiers=disqualifiers,
        missing_information=sorted(set(missing_info)),
        requires_human_review=(status == "REQUIRES_HUMAN_REVIEW"),
        data_completeness=completeness,
        notes=notes,
        evaluations=evaluations,
    )
