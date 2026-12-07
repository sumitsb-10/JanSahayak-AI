# JanSahayak AI QA & Reliability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce real, reproducible testing evidence for JanSahayak AI, fix critical reliability/security defects, and publish a QA report with measured results.

**Architecture:** Offline-first pytest suite (mocked LLM/retriever, real deterministic engine), a 20-case synthetic evaluation dataset, and an evaluation harness that writes JSON, Markdown, and a static HTML dashboard from actual runs. Product fixes are TDD-driven.

**Tech Stack:** Python 3.13, pytest, FastAPI TestClient, LangChain Documents, SQLite, vanilla HTML/CSS/JS dashboard.

**Spec:** Approved design in session 2026-12-07 (user-approved short design).

## Global Constraints
- No live LLM or network calls in tests. No fabricated metrics; every number comes from a runnable command.
- All tests must pass offline with `python -m pytest tests/ -v`.
- Do not weaken existing security checks or existing passing tests.
- Preserve public response schemas.

## Review Focus
1. A forged/unsupported LLM claim must never flip a deterministic verdict.
2. Unknown profile fields must never produce `eligible=True`.
3. Admin endpoints must deny access when no admin key is configured.
4. Untrusted LLM/user text must never be rendered as raw HTML.
5. Malformed LLM JSON and corrupt PDFs must degrade gracefully, not crash.

---

### Task 1: Synthetic evaluation dataset

**Files:**
- Create: `evaluation/dataset.json`
- Create: `evaluation/run_evaluation.py`
- Test: `tests/test_evaluation_dataset.py`

**Interfaces:**
- Produces: `evaluation/dataset.json` — list of `{id, scenario, description, profile, expected: {scheme_id: status}, expected_missing_fields: []}`.
- Produces: `evaluate_cases() -> dict` in `evaluation/run_evaluation.py` returning `{cases, metrics, api_reliability}`.

- [ ] Write 20 cases covering: profile validation, missing mandatory info, income below/above/equal threshold, age lower/upper boundaries, OR alternatives, exclusions, conflicting rules, missing document.
- [ ] Write parametrized test asserting each case's expected status against `extract_scheme_rules` + `evaluate_scheme_rules`.
- [ ] Run tests; record actual failures before fixes.

### Task 2: Deterministic rule unit tests

**Files:**
- Create: `tests/test_profile_validation.py`
- Create: `tests/test_eligibility_rules.py`

- [ ] Profile validation: explicit age/income/area/occupation/category extraction; unknown preservation; education level extraction.
- [ ] Missing mandatory info: non-empty `missing_information`, status `NEEDS_MORE_INFORMATION`, `eligible=False`.
- [ ] Income thresholds: `<=` equality passes, above fails.
- [ ] Age boundaries: inclusive lower/upper, just-outside fails.
- [ ] OR pathways: one passing alternative passes; all failing alternatives fail.
- [ ] Exclusions: `bool_true`, `eq`, `contains_any` exclusion operators all override matches.
- [ ] Conflicting rules: hard exclusion wins over satisfied criteria.
- [ ] Data completeness counts criteria units correctly.

### Task 3: Mocked LLM resilience tests

**Files:**
- Create: `tests/test_llm_resilience.py`

- [ ] Malformed eligibility JSON → conservative `eligible=False`, no crash.
- [ ] Malformed application JSON → safe fallback lists.
- [ ] Unsupported LLM claim cannot override deterministic exclusion (assert LLM is never called).
- [ ] Missing source metadata is backfilled by evidence-verification stage.
- [ ] Every extracted rule has document, quotation, section, rule id.
- [ ] Fabricated URL/helpline from LLM is cleared when absent from source.

### Task 4: API integration + security tests

**Files:**
- Create: `tests/test_api_security.py`
- Create: `tests/test_api_integration.py`

- [ ] Admin endpoints deny when `ADMIN_API_KEY` unset; reject wrong key; accept correct key.
- [ ] Upload validation: extension, empty, oversize, magic bytes, path traversal.
- [ ] CORS: allowed origin echoed, disallowed origin absent.
- [ ] Rate limiting returns 429 with `Retry-After`.
- [ ] Pipeline timeout returns 504.
- [ ] Internal errors return generic detail (no stack/exception/secret leakage).
- [ ] Configured API keys never appear in any JSON response.
- [ ] Query schema, validation 422, scheme detail 404.

### Task 5: End-to-end workflow tests

**Files:**
- Create: `tests/test_e2e_workflow.py`

- [ ] Full pipeline with mocked retrieval + explainer and real engine: eligible, evidence complete, guides grounded.
- [ ] Multi-scheme conflicting outcomes in one run.
- [ ] Incomplete profile → needs-more-info, zero guides.
- [ ] Irrelevant retrieval → zero eligible (conservative).
- [ ] Case save/read/delete through API.

### Task 6: Critical defect fixes (TDD)

**Files:**
- Modify: `backend/main.py`, `backend/models.py`, `backend/scheme_catalog.py`
- Modify: `agents/eligibility_engine.py`, `agents/profile_validator.py`, `agents/rule_extractor.py`, `agents/retrieval_agent.py`, `agents/application_agent.py`
- Create: `backend/rate_limit.py`
- Create: `frontend/render_utils.py`
- Modify: `frontend/app.py`, `config.py`, `.gitignore`

- [ ] Deny admin endpoints by default (`503` when no key configured).
- [ ] Add per-IP rate limiting dependency (configurable, reset hook for tests).
- [ ] Add bounded pipeline timeout returning `504`.
- [ ] Stop logging citizen-derived text; log lengths/counts only.
- [ ] Escape untrusted text in Streamlit rendering.
- [ ] Fix missing-document matching false positives.
- [ ] Fix exclusion operator handling and completeness counting.
- [ ] Extract education level from free text.
- [ ] Add grounded rules for `bbbp_pc_pndt`, `pmgsy`, `pm_surya_ghar`.
- [ ] Add relevance guard for retrieval results.
- [ ] Harden error responses and `.gitignore`.

### Task 7: Evaluation harness, dashboard, QA report

**Files:**
- Create: `evaluation/results/evaluation_report.json` (generated)
- Create: `evaluation/results/EVALUATION.md` (generated)
- Create: `evaluation/dashboard.html` (generated)
- Create: `QA_REPORT.md`

- [ ] Run harness: eligibility accuracy, missing-info detection rate, evidence completeness, rule extraction correctness, API reliability/latency.
- [ ] Generate dashboard from actual results only.
- [ ] Run full suite and write QA report with pass/fail counts, defects fixed, limitations.

## Self-Review
- [x] Every user-required test category maps to a task.
- [x] Every measured metric comes from harness output.
- [x] Security inspection items map to Task 4/6.
- [x] No task depends on live API credentials.
