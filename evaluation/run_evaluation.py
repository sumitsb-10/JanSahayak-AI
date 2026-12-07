"""
evaluation/run_evaluation.py
Runs the synthetic evaluation dataset through the real deterministic engine and
measures API-layer reliability. Writes actual results to JSON, Markdown and a
static HTML dashboard. No live LLM or network calls are made.

Usage:
    python evaluation/run_evaluation.py
"""
from __future__ import annotations

import json
import os
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient
from langchain_core.documents import Document

import config
from backend.models import CitizenProfileInput
from backend.main import app
from backend.scheme_catalog import get_scheme_by_id
from agents.profile_validator import validate_and_normalize_profile
from agents.rule_extractor import extract_scheme_rules
from agents.eligibility_engine import evaluate_scheme_rules
from agents.pipeline import NavigatorResult
from agents.eligibility_agent import EligibilityResult
from agents.application_agent import ApplicationGuide

DATASET_PATH = os.path.join(ROOT, "evaluation", "dataset.json")
RESULTS_DIR = os.path.join(ROOT, "evaluation", "results")
DASHBOARD_PATH = os.path.join(ROOT, "evaluation", "dashboard.html")
PYTEST_LOG_PATH = os.path.join(RESULTS_DIR, "pytest_verbose.txt")


def _pytest_summary() -> dict | None:
    """Read the latest pytest log, if present, and extract its final summary."""
    if not os.path.exists(PYTEST_LOG_PATH):
        return None
    with open(PYTEST_LOG_PATH, "rb") as fh:
        raw = fh.read()
    # PowerShell's `>` redirect writes UTF-16LE; Linux/CI shells write UTF-8.
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw[:200]:
        text = raw.decode("utf-16", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")
    counts: dict[str, int] = {}
    for name in ("passed", "failed", "skipped", "error", "errors"):
        found = re.search(rf"(\d+) {name}\b", text)
        if found:
            counts[name] = int(found.group(1))
    if "passed" not in counts:
        return None
    duration = re.search(r" in ([\d.]+)s", text)
    if not duration:
        return None
    return {
        "passed": counts.get("passed", 0),
        "failed": counts.get("failed", 0) + counts.get("error", 0) + counts.get("errors", 0),
        "skipped": counts.get("skipped", 0),
        "seconds": float(duration.group(1)),
        "source": os.path.relpath(PYTEST_LOG_PATH, ROOT),
    }


def _document(scheme_id: str) -> Document:
    cat = get_scheme_by_id(scheme_id)
    if cat is None:
        raise KeyError(f"Unknown scheme id in dataset: {scheme_id}")
    return Document(
        page_content=cat["content"],
        metadata={
            "id": cat["id"],
            "title": cat["title"],
            "ministry": cat["ministry"],
            "official_url": cat["official_url"],
            "document_name": f"{cat['title']} — Official Guidelines",
            "source": "sample_schemes",
        },
    )


def _evaluate_eligibility(dataset: list[dict]) -> dict:
    case_rows = []
    rule_records = []
    evidence_records = []
    missing_cases = 0
    missing_detected = 0

    correct = 0
    total = 0
    by_scenario: dict[str, dict] = {}

    for case in dataset:
        profile = validate_and_normalize_profile(
            case["description"], CitizenProfileInput(**case["profile"])
        )
        row = {
            "id": case["id"],
            "scenario": case["scenario"],
            "schemes": [],
        }
        for scheme_id, expected in case["expected"].items():
            doc = _document(scheme_id)
            rules = extract_scheme_rules(doc)
            verdict = evaluate_scheme_rules(rules, profile)
            total += 1
            is_correct = verdict.status == expected
            correct += 1 if is_correct else 0

            scenario = by_scenario.setdefault(
                case["scenario"], {"total": 0, "correct": 0}
            )
            scenario["total"] += 1
            scenario["correct"] += 1 if is_correct else 0

            for rule_obj in rules:
                rule_records.append(
                    {
                        "scheme_id": scheme_id,
                        "rule_id": rule_obj.rule_id,
                        "type": rule_obj.rule_type,
                        "has_metadata": bool(
                            rule_obj.rule_id
                            and rule_obj.source_document.strip()
                            and rule_obj.section_heading.strip()
                            and rule_obj.supporting_quotation.strip()
                        ),
                        "verbatim": rule_obj.supporting_quotation.strip()
                        in (doc.page_content or ""),
                    }
                )

            for ev in verdict.evaluations:
                evidence_records.append(
                    {
                        "rule_id": ev.rule.rule_id,
                        "quotation": bool(ev.rule.supporting_quotation.strip()),
                        "document": bool(ev.rule.source_document.strip()),
                        "section": bool(ev.rule.section_heading.strip()),
                    }
                )

            expected_missing = case.get("expected_missing_fields", [])
            if expected == "NEEDS_MORE_INFORMATION":
                missing_cases += 1
                found = set(verdict.missing_information)
                if expected_missing and all(f in found for f in expected_missing):
                    missing_detected += 1
                elif not expected_missing and found:
                    missing_detected += 1

            row["schemes"].append(
                {
                    "scheme_id": scheme_id,
                    "scheme_title": doc.metadata["title"],
                    "expected": expected,
                    "actual": verdict.status,
                    "correct": is_correct,
                    "eligible": verdict.eligible,
                    "confidence": verdict.confidence,
                    "data_completeness": verdict.data_completeness,
                    "missing_information": verdict.missing_information,
                    "disqualifiers": verdict.disqualifiers,
                    "evidence_count": len(verdict.evaluations),
                }
            )
        case_rows.append(row)

    metadata_ok = sum(1 for r in rule_records if r["has_metadata"])
    verbatim_ok = sum(1 for r in rule_records if r["verbatim"])
    evidence_ok = sum(
        1
        for ev in evidence_records
        if ev["quotation"] and ev["document"] and ev["section"]
    )

    return {
        "cases": case_rows,
        "metrics": {
            "eligibility_accuracy": {
                "correct": correct,
                "total": total,
                "rate": round(correct / total, 4) if total else 0.0,
                "by_scenario": {
                    name: {
                        "correct": v["correct"],
                        "total": v["total"],
                        "rate": round(v["correct"] / v["total"], 4)
                        if v["total"]
                        else 0.0,
                    }
                    for name, v in sorted(by_scenario.items())
                },
            },
            "rule_extraction_correctness": {
                "total_rules": len(rule_records),
                "metadata_complete": metadata_ok,
                "metadata_rate": round(metadata_ok / len(rule_records), 4)
                if rule_records
                else 0.0,
                "verbatim_quotation": verbatim_ok,
                "verbatim_rate": round(verbatim_ok / len(rule_records), 4)
                if rule_records
                else 0.0,
            },
            "missing_information_detection": {
                "cases": missing_cases,
                "detected": missing_detected,
                "rate": round(missing_detected / missing_cases, 4)
                if missing_cases
                else 0.0,
            },
            "evidence_reference_completeness": {
                "references": len(evidence_records),
                "complete": evidence_ok,
                "rate": round(evidence_ok / len(evidence_records), 4)
                if evidence_records
                else 0.0,
            },
        },
    }


def _mock_pipeline_result() -> NavigatorResult:
    return NavigatorResult(
        plain_summary="Synthetic reliability probe.",
        eligible_scheme_count=1,
        scheme_titles=["PM-KISAN"],
        application_guides=[
            ApplicationGuide(
                scheme_id="pm_kisan",
                scheme_title="PM-KISAN",
                ministry="Ministry of Agriculture & Farmers Welfare",
                required_documents=["Aadhaar card"],
                application_steps=["Step 1: Visit pmkisan.gov.in"],
                apply_url="https://pmkisan.gov.in",
                verified_url=True,
                helpline="155261",
                verified_helpline=True,
                estimated_time="2-4 weeks",
                tips=[],
                matched_criteria=["Farmer family"],
                notes="Core criteria matched",
            )
        ],
        eligibility_results=[
            EligibilityResult(
                scheme_id="pm_kisan",
                scheme_title="PM-KISAN",
                ministry="Ministry of Agriculture & Farmers Welfare",
                eligible=True,
                confidence="high",
                status="POTENTIALLY_ELIGIBLE",
                matched_criteria=["Farmer family"],
                notes="Core criteria matched",
                data_completeness=100,
            )
        ],
    )


def _measure_api_reliability(rounds: int = 5) -> dict:
    """Measure the API layer with a mocked pipeline (no LLM/network calls)."""
    # The harness deliberately disables the abuse limiter while measuring.
    config.RATE_LIMIT_PER_MINUTE = 1_000_000
    client = TestClient(app)
    samples = [
        ("GET", "/health", None),
        ("GET", "/schemes", None),
        ("GET", "/schemes/pm_kisan", None),
        ("GET", "/cases", None),
        ("GET", "/openapi.json", None),
        ("POST", "/query", {"description": "I am a 40-year-old farmer with land."}),
    ]
    expected_codes = {"GET": 200, "POST": 200}

    latencies: list[float] = []
    successes = 0
    failures: list[dict] = []

    # Warm-up requests are excluded from the measurement.
    client.get("/health")

    with patch("backend.main.run_pipeline", return_value=_mock_pipeline_result()):
        for _ in range(rounds):
            for method, path, payload in samples:
                started = time.perf_counter()
                if method == "GET":
                    response = client.get(path)
                else:
                    response = client.post(path, json=payload)
                elapsed_ms = (time.perf_counter() - started) * 1000
                latencies.append(elapsed_ms)
                if response.status_code == expected_codes[method]:
                    successes += 1
                else:
                    failures.append(
                        {"method": method, "path": path, "status": response.status_code}
                    )

    ordered = sorted(latencies)

    def percentile(p: float) -> float:
        if not ordered:
            return 0.0
        index = min(len(ordered) - 1, int(round((p / 100) * (len(ordered) - 1))))
        return round(ordered[index], 2)

    return {
        "requests": len(latencies),
        "successful": successes,
        "success_rate": round(successes / len(latencies), 4) if latencies else 0.0,
        "failures": failures,
        "latency_ms": {
            "mean": round(statistics.mean(latencies), 2) if latencies else 0.0,
            "p50": percentile(50),
            "p95": percentile(95),
            "max": round(max(latencies), 2) if latencies else 0.0,
        },
        "scope": "Local FastAPI TestClient; pipeline mocked; no live LLM or network calls.",
    }


def _render_markdown(report: dict) -> str:
    metrics = report["metrics"]
    eligibility = metrics["eligibility_accuracy"]
    rules = metrics["rule_extraction_correctness"]
    missing = metrics["missing_information_detection"]
    evidence = metrics["evidence_reference_completeness"]
    api = report["api_reliability"]
    pytest_summary = report.get("pytest")

    lines = [
        "# JanSahayak AI — Evaluation Results",
        "",
        f"Generated: {report['generated_at']}",
        f"Dataset: {report['dataset_path']} ({len(report['cases'])} cases)",
        "",
        "> All values below are produced by `python evaluation/run_evaluation.py`.",
        "> They are not estimates or projections.",
        "",
        "## Summary",
        "",
        "| Metric | Result |",
        "|---|---|",
        f"| Eligibility decision accuracy | {eligibility['correct']}/{eligibility['total']} ({eligibility['rate'] * 100:.2f}%) |",
        f"| Rule extraction metadata completeness | {rules['metadata_complete']}/{rules['total_rules']} ({rules['metadata_rate'] * 100:.2f}%) |",
        f"| Rule quotation verbatim grounding | {rules['verbatim_quotation']}/{rules['total_rules']} ({rules['verbatim_rate'] * 100:.2f}%) |",
        f"| Missing-information detection | {missing['detected']}/{missing['cases']} ({missing['rate'] * 100:.2f}%) |",
        f"| Evidence reference completeness | {evidence['complete']}/{evidence['references']} ({evidence['rate'] * 100:.2f}%) |",
        f"| API success rate (mocked pipeline) | {api['successful']}/{api['requests']} ({api['success_rate'] * 100:.2f}%) |",
        *(
            [
                f"| Pytest suite | {pytest_summary['passed']} passed, "
                f"{pytest_summary['failed']} failed, "
                f"{pytest_summary['skipped']} skipped "
                f"({pytest_summary['seconds']}s) |"
            ]
            if pytest_summary
            else []
        ),
        "",
        "## API latency (local TestClient)",
        "",
        f"- Mean: {api['latency_ms']['mean']} ms",
        f"- p50: {api['latency_ms']['p50']} ms",
        f"- p95: {api['latency_ms']['p95']} ms",
        f"- Max: {api['latency_ms']['max']} ms",
        f"- Scope: {api['scope']}",
        "",
        "## Accuracy by scenario",
        "",
        "| Scenario | Correct | Total | Rate |",
        "|---|---|---|---|",
    ]
    for name, data in eligibility["by_scenario"].items():
        lines.append(
            f"| {name} | {data['correct']} | {data['total']} | {data['rate'] * 100:.1f}% |"
        )

    failures = [
        (case["id"], scheme)
        for case in report["cases"]
        for scheme in case["schemes"]
        if not scheme["correct"]
    ]
    lines += ["", "## Case results", "", "| Case | Scheme | Expected | Actual | Correct |", "|---|---|---|---|---|"]
    for case in report["cases"]:
        for scheme in case["schemes"]:
            lines.append(
                f"| {case['id']} | {scheme['scheme_id']} | {scheme['expected']} | "
                f"{scheme['actual']} | {'YES' if scheme['correct'] else 'NO'} |"
            )

    if failures:
        lines += ["", f"**Failures:** {len(failures)}"]
    else:
        lines += ["", "**Failures:** 0"]

    lines += [
        "",
        "## Interpretation and limitations",
        "",
        "- The dataset is synthetic and curated against the scheme documents in "
        "`data/sample_schemes.py`; it is not an independent external holdout.",
        "- Eligibility is evaluated per expected scheme, not by live semantic retrieval.",
        "- API reliability measures the FastAPI layer locally with the LLM pipeline mocked; "
        "it does not measure Gemini/Groq availability or network latency.",
        "- PDF parsing, authentication, rate limiting, CORS and upload validation are covered "
        "by the pytest suite rather than this table.",
        "",
    ]
    return "\n".join(lines)


def _render_dashboard(report: dict) -> str:
    metrics = report["metrics"]
    eligibility = metrics["eligibility_accuracy"]
    rules = metrics["rule_extraction_correctness"]
    missing = metrics["missing_information_detection"]
    evidence = metrics["evidence_reference_completeness"]
    api = report["api_reliability"]
    pytest_summary = report.get("pytest")

    cards = [
        ("Eligibility accuracy", f"{eligibility['rate'] * 100:.1f}%",
         f"{eligibility['correct']} / {eligibility['total']} decisions"),
        ("Rule metadata", f"{rules['metadata_rate'] * 100:.1f}%",
         f"{rules['metadata_complete']} / {rules['total_rules']} rules"),
        ("Verbatim grounding", f"{rules['verbatim_rate'] * 100:.1f}%",
         f"{rules['verbatim_quotation']} / {rules['total_rules']} quotations"),
        ("Missing-info detection", f"{missing['rate'] * 100:.1f}%",
         f"{missing['detected']} / {missing['cases']} cases"),
        ("Evidence completeness", f"{evidence['rate'] * 100:.1f}%",
         f"{evidence['complete']} / {evidence['references']} references"),
        ("API success rate", f"{api['success_rate'] * 100:.1f}%",
         f"{api['successful']} / {api['requests']} requests"),
    ]
    if pytest_summary:
        cards.append(
            (
                "Pytest suite",
                f"{pytest_summary['passed']}",
                f"passed · {pytest_summary['failed']} failed · "
                f"{pytest_summary['skipped']} skipped",
            )
        )

    card_html = "\n".join(
        f"""<div class="card"><div class="label">{label}</div>
        <div class="value">{value}</div><div class="sub">{sub}</div></div>"""
        for label, value, sub in cards
    )

    rows = []
    for case in report["cases"]:
        for scheme in case["schemes"]:
            status = "pass" if scheme["correct"] else "fail"
            rows.append(
                f"<tr class='{status}'><td>{case['id']}</td><td>{scheme['scheme_id']}</td>"
                f"<td>{scheme['expected']}</td><td>{scheme['actual']}</td>"
                f"<td>{'PASS' if scheme['correct'] else 'FAIL'}</td>"
                f"<td>{scheme['data_completeness']}%</td><td>{scheme['evidence_count']}</td></tr>"
            )

    scenario_rows = "\n".join(
        f"<tr><td>{name}</td><td>{data['correct']}</td><td>{data['total']}</td>"
        f"<td>{data['rate'] * 100:.1f}%</td></tr>"
        for name, data in eligibility["by_scenario"].items()
    )

    pytest_html = ""
    if pytest_summary:
        pytest_html = f"""<section>
  <h2>Pytest suite (<code>{pytest_summary['source']}</code>)</h2>
  <table>
    <tr><th>Passed</th><th>Failed</th><th>Skipped</th><th>Duration</th></tr>
    <tr><td>{pytest_summary['passed']}</td><td>{pytest_summary['failed']}</td>
        <td>{pytest_summary['skipped']}</td><td>{pytest_summary['seconds']}s</td></tr>
  </table>
</section>"""

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JanSahayak AI — QA Evaluation Dashboard</title>
<style>
:root {{ --bg:#0b1220; --panel:#121c2f; --text:#e6edf7; --muted:#93a4c0;
        --green:#2fbf71; --red:#e5484d; --accent:#5aa9ff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:Segoe UI, system-ui, sans-serif; background:var(--bg);
        color:var(--text); }}
header {{ padding:32px 40px 12px; }}
h1 {{ margin:0 0 6px; font-size:26px; }}
.subtitle {{ color:var(--muted); font-size:14px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
         gap:16px; padding:20px 40px; }}
.card {{ background:var(--panel); border:1px solid #1f2d47; border-radius:12px;
         padding:18px; }}
.label {{ color:var(--muted); font-size:12px; text-transform:uppercase;
          letter-spacing:.08em; }}
.value {{ font-size:30px; font-weight:700; margin:8px 0 2px; color:var(--accent); }}
.sub {{ color:var(--muted); font-size:12px; }}
section {{ padding:10px 40px 30px; }}
h2 {{ font-size:18px; margin:18px 0 10px; }}
table {{ width:100%; border-collapse:collapse; background:var(--panel);
         border-radius:10px; overflow:hidden; font-size:13px; }}
th,td {{ padding:9px 12px; text-align:left; border-bottom:1px solid #1f2d47; }}
th {{ color:var(--muted); font-weight:600; background:#0f1829; }}
tr.fail td {{ color:#ffb3b5; }}
.badge {{ display:inline-block; padding:2px 8px; border-radius:999px;
          font-size:11px; background:#173428; color:var(--green); }}
footer {{ color:var(--muted); font-size:12px; padding:0 40px 40px; }}
</style>
</head>
<body>
<header>
  <h1>JanSahayak AI — QA Evaluation Dashboard</h1>
  <div class="subtitle">Generated {report['generated_at']} · dataset: {len(report['cases'])} synthetic cases ·
  all figures from an actual run of <code>evaluation/run_evaluation.py</code></div>
</header>
<div class="grid">{card_html}</div>
<section>
  <h2>API latency (local TestClient, pipeline mocked)</h2>
  <table>
    <tr><th>Mean</th><th>p50</th><th>p95</th><th>Max</th><th>Requests</th></tr>
    <tr><td>{api['latency_ms']['mean']} ms</td><td>{api['latency_ms']['p50']} ms</td>
        <td>{api['latency_ms']['p95']} ms</td><td>{api['latency_ms']['max']} ms</td>
        <td>{api['requests']}</td></tr>
  </table>
</section>
{pytest_html}
<section>
  <h2>Accuracy by scenario</h2>
  <table><tr><th>Scenario</th><th>Correct</th><th>Total</th><th>Rate</th></tr>
  {scenario_rows}</table>
</section>
<section>
  <h2>Case results</h2>
  <table>
    <tr><th>Case</th><th>Scheme</th><th>Expected</th><th>Actual</th><th>Result</th>
        <th>Completeness</th><th>Evidence refs</th></tr>
    {''.join(rows)}
  </table>
</section>
<footer>
  Scope: synthetic dataset, per-scheme deterministic evaluation; API reliability measured
  locally with the LLM pipeline mocked. No live model or network calls. See
  <code>evaluation/results/EVALUATION.md</code> for limitations.
</footer>
</body>
</html>
"""


def main() -> dict:
    with open(DATASET_PATH, encoding="utf-8") as fh:
        dataset = json.load(fh)

    eligibility = _evaluate_eligibility(dataset)
    api_reliability = _measure_api_reliability()
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_path": os.path.relpath(DATASET_PATH, ROOT),
        "cases": eligibility["cases"],
        "metrics": eligibility["metrics"],
        "api_reliability": api_reliability,
        "pytest": _pytest_summary(),
    }

    os.makedirs(RESULTS_DIR, exist_ok=True)
    report_path = os.path.join(RESULTS_DIR, "evaluation_report.json")
    markdown_path = os.path.join(RESULTS_DIR, "EVALUATION.md")

    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    with open(markdown_path, "w", encoding="utf-8") as fh:
        fh.write(_render_markdown(report))
    with open(DASHBOARD_PATH, "w", encoding="utf-8") as fh:
        fh.write(_render_dashboard(report))

    m = report["metrics"]
    print(
        "Eligibility accuracy: "
        f"{m['eligibility_accuracy']['correct']}/{m['eligibility_accuracy']['total']} "
        f"({m['eligibility_accuracy']['rate'] * 100:.2f}%)"
    )
    print(
        "Rule metadata completeness: "
        f"{m['rule_extraction_correctness']['metadata_complete']}/"
        f"{m['rule_extraction_correctness']['total_rules']} "
        f"({m['rule_extraction_correctness']['metadata_rate'] * 100:.2f}%)"
    )
    print(
        "Missing-information detection: "
        f"{m['missing_information_detection']['detected']}/"
        f"{m['missing_information_detection']['cases']} "
        f"({m['missing_information_detection']['rate'] * 100:.2f}%)"
    )
    print(
        "Evidence completeness: "
        f"{m['evidence_reference_completeness']['complete']}/"
        f"{m['evidence_reference_completeness']['references']} "
        f"({m['evidence_reference_completeness']['rate'] * 100:.2f}%)"
    )
    print(
        "API success rate: "
        f"{api_reliability['successful']}/{api_reliability['requests']} "
        f"({api_reliability['success_rate'] * 100:.2f}%)"
    )
    print(f"Wrote {report_path}")
    print(f"Wrote {markdown_path}")
    print(f"Wrote {DASHBOARD_PATH}")
    return report


if __name__ == "__main__":
    main()
