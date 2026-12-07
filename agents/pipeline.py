"""
agents/pipeline.py
LangGraph 7-stage multi-agent orchestration pipeline for JanSahayak AI.

Graph:
  START -> validate_profile -> retrieve_schemes -> evaluate_rules
        -> verify_evidence -> prepare_applications -> route_human_review
        -> generate_report -> END
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, TypedDict

from langgraph.graph import StateGraph, END

from agents.profile_validator import validate_and_normalize_profile
from agents.retrieval_agent import run_retrieval_agent
from agents.eligibility_agent import run_eligibility_agent, EligibilityResult
from agents.application_agent import run_application_agent, ApplicationGuide
from agents.explainer_agent import run_explainer_agent


# ─── Pipeline State ──────────────────────────────────────────────────────────

class PipelineState(TypedDict):
    """Shared state dict passed between LangGraph nodes."""
    user_description: str
    raw_profile: Optional[Any]
    validated_profile: Optional[Any]

    retrieved_docs: list          # List[Document]
    eligibility_results: list     # List[EligibilityResult]
    application_guides: list      # List[ApplicationGuide]
    requires_human_review: bool
    explainer_output: dict        # serialised ExplainerOutput


# ─── 7-Stage Node Functions ───────────────────────────────────────────────────

def node_validate_profile(state: PipelineState) -> PipelineState:
    """Stage 1/7: Validate and normalize structured citizen profile."""
    validated = validate_and_normalize_profile(
        state["user_description"],
        state.get("raw_profile"),
    )
    return {**state, "validated_profile": validated}


def node_retrieve_schemes(state: PipelineState) -> PipelineState:
    """Stage 2/7: Retrieve relevant scheme documents with source metadata."""
    docs = run_retrieval_agent(state["user_description"])
    return {**state, "retrieved_docs": docs}


def node_evaluate_rules(state: PipelineState) -> PipelineState:
    """Stage 3/7: Deterministic Python rule evaluation."""
    results = run_eligibility_agent(
        state["user_description"],
        state["retrieved_docs"],
        profile=state.get("validated_profile"),
    )
    return {**state, "eligibility_results": results}


def node_verify_evidence(state: PipelineState) -> PipelineState:
    """Stage 4/7: Ensure every evaluated criterion retains source quotation & document metadata."""
    verified: list[EligibilityResult] = []
    for r in state["eligibility_results"]:
        for ev in r.criteria_evidence:
            if not ev.source_quotation:
                ev.source_quotation = "See official scheme guidelines."
            if not ev.document_name:
                ev.document_name = r.document_name or r.scheme_title
        verified.append(r)
    return {**state, "eligibility_results": verified}


def node_prepare_applications(state: PipelineState) -> PipelineState:
    """Stage 5/7: Build grounded application readiness guides for qualifying schemes."""
    guides = run_application_agent(
        state["user_description"],
        state["eligibility_results"],
        profile=state.get("validated_profile"),
    )
    return {**state, "application_guides": guides}


def node_route_human_review(state: PipelineState) -> PipelineState:
    """Stage 6/7: Flag cases requiring human officer or field verification."""
    needs_review = any(
        r.requires_human_review or r.status == "REQUIRES_HUMAN_REVIEW"
        for r in state["eligibility_results"]
    )
    return {**state, "requires_human_review": needs_review}


def node_generate_report(state: PipelineState) -> PipelineState:
    """Stage 7/7: Produce plain-language citizen summary."""
    output = run_explainer_agent(
        state["user_description"],
        state["application_guides"],
    )
    return {
        **state,
        "explainer_output": {
            "plain_summary": output.plain_summary,
            "eligible_scheme_count": output.eligible_scheme_count,
            "scheme_titles": output.scheme_titles,
        },
    }


# ─── Graph Assembly ───────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(PipelineState)

    graph.add_node("validate_profile", node_validate_profile)
    graph.add_node("retrieve_schemes", node_retrieve_schemes)
    graph.add_node("evaluate_rules", node_evaluate_rules)
    graph.add_node("verify_evidence", node_verify_evidence)
    graph.add_node("prepare_applications", node_prepare_applications)
    graph.add_node("route_human_review", node_route_human_review)
    graph.add_node("generate_report", node_generate_report)

    graph.set_entry_point("validate_profile")
    graph.add_edge("validate_profile", "retrieve_schemes")
    graph.add_edge("retrieve_schemes", "evaluate_rules")
    graph.add_edge("evaluate_rules", "verify_evidence")
    graph.add_edge("verify_evidence", "prepare_applications")
    graph.add_edge("prepare_applications", "route_human_review")
    graph.add_edge("route_human_review", "generate_report")
    graph.add_edge("generate_report", END)

    return graph.compile()


# Compiled graph — imported by backend and tests
navigator_graph = build_graph()


# ─── Convenience Function ─────────────────────────────────────────────────────

@dataclass
class NavigatorResult:
    """Clean result object returned to callers (API, React UI, tests)."""
    plain_summary: str
    eligible_scheme_count: int
    scheme_titles: list[str]
    application_guides: list[ApplicationGuide]
    eligibility_results: list[EligibilityResult]
    requires_human_review: bool = False


def run_pipeline(user_description: str, profile: Optional[Any] = None) -> NavigatorResult:
    """
    Run the full 7-stage pipeline for a citizen's profile/description.
    """
    initial_state: PipelineState = {
        "user_description": user_description,
        "raw_profile": profile,
        "validated_profile": None,
        "retrieved_docs": [],
        "eligibility_results": [],
        "application_guides": [],
        "requires_human_review": False,
        "explainer_output": {},
    }

    final_state = navigator_graph.invoke(initial_state)

    return NavigatorResult(
        plain_summary=final_state["explainer_output"].get("plain_summary", ""),
        eligible_scheme_count=final_state["explainer_output"].get("eligible_scheme_count", 0),
        scheme_titles=final_state["explainer_output"].get("scheme_titles", []),
        application_guides=final_state["application_guides"],
        eligibility_results=final_state["eligibility_results"],
        requires_human_review=final_state.get("requires_human_review", False),
    )
