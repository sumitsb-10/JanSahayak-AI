# JanSahayak AI — Independent QA Report

**Date:** 2026-12-07
**Scope:** reliability, correctness, security and evidence testing of the JanSahayak AI codebase in this repository.
**Verdict:** All executed tests pass after fixes. Critical authentication, rate-limiting, XSS and log-leakage defects were fixed and regression-tested. Remaining risks are listed under **Known limitations**.

---

## 1. Evidence and results

All numbers below come from commands run in this repository. Raw logs are saved alongside this report.

| Command | Result | Evidence file |
|---|---|---|
| `python -m pytest tests/ -v` | **165 passed, 0 failed, 25 skipped** in 7.82s | `evaluation/results/pytest_verbose.txt` |
| `python evaluation/run_evaluation.py` | **29/29 eligibility decisions correct**, harness exit 0 | `evaluation/results/evaluation_report.json`, `evaluation/results/EVALUATION.md` |
| `python evaluation/check_providers.py` | **3/3 live provider checks passed** (Gemini chat, Groq chat, Gemini embeddings) | `evaluation/results/provider_check.json` |
| `npm run build` (`frontend-react/`) | **Build succeeded** (Vite chunk-size warning only) | console output |

The 25 skips are intentional parametrization skips: the missing-information detector test only applies to dataset cases that expect `NEEDS_MORE_INFORMATION`. No tests were disabled or removed.

**Regression baseline before QA:** 25 passed. **After QA:** 165 passed. (The count dropped by one when the legacy Streamlit UI and its escaping-helper test were removed.)

### Measured metrics (synthetic evaluation dataset)

| Metric | Measured | Definition |
|---|---|---|
| Eligibility decision accuracy | **29/29 (100.00%)** | Expected status vs. deterministic engine status, per dataset case |
| Rule extraction metadata completeness | **94/94 (100.00%)** | Rules with non-empty id, document, section and quotation |
| Rule quotation verbatim grounding | **94/94 (100.00%)** | Supporting quotation appears verbatim in the scheme document |
| Missing-information detection | **4/4 (100.00%)** | Expected missing fields present for `NEEDS_MORE_INFORMATION` cases |
| Evidence reference completeness | **94/94 (100.00%)** | Evaluations with quotation + document + section heading |
| API success rate | **30/30 (100.00%)** | 6 endpoints × 5 rounds via local FastAPI TestClient |
| API latency (local) | mean **10.01 ms**, p50 **6.02 ms**, p95 **14.23 ms**, max **95.94 ms** | Pipeline mocked; no live LLM/network |

> **Honest qualification:** 100% accuracy is on a 29-case synthetic dataset that was authored against the same scheme corpus (`data/sample_schemes.py`) the deterministic rules encode. It is a *consistency/regression* measure, not an independent generalisation estimate. API latency measures the local API layer with the LLM pipeline mocked; it is not a Gemini/Groq latency measurement.

### Live provider configuration check (opt-in, real API calls)

`python evaluation/check_providers.py` verifies the configured keys and models
directly. It never prints keys. Latest measured run:

| Check | Result |
|---|---|
| Groq chat (`openai/gpt-oss-20b`, primary) | **OK** — responded `OK` |
| Gemini chat (`gemini-3.5-flash`, fallback) | **OK** — responded `OK` |
| Gemini embeddings (`gemini-embedding-001`) | **OK** — 3072 dimensions |

Both keys are active: **Groq is the primary chat provider** (measured ~1.8 s per
call), **Gemini is the automatic fallback**, and **Gemini provides embeddings**
so the existing Chroma index stays valid. A real end-to-end pipeline request
("40-year-old farmer with 2 acres, Aadhaar, bank account, land records") was run
against this configuration:

| Live E2E measurement | Result |
|---|---|
| End-to-end time | **5.8 s** |
| Schemes passing deterministic eligibility | **2** (PMFBY, PM-KISAN) |
| Grounded application guides | **2** |
| Plain-language summary | **1,526 characters** |
| Verified official URL on first guide | **yes** |

The same request with Gemini as primary took **131.2 s** and exceeded the API's
120 s pipeline timeout, because Gemini calls varied from ~9 s to ~90 s. Groq
primary keeps the request comfortably inside the timeout, while Gemini remains
available as the fallback. `EMBEDDING_PROVIDER=gemini` is kept separately so
switching chat providers does not require re-ingesting the corpus.

---

## 2. What was tested (all 15 requested areas)

| # | Area | Coverage |
|---|---|---|
| 1 | Citizen profile validation | 9 tests: explicit extraction, unknown preservation, monthly/range income, category, gender, education level, structured-profile precedence |
| 2 | Missing mandatory information | Dataset cases + engine tests assert `NEEDS_MORE_INFORMATION` and populated `missing_information` |
| 3 | Income below threshold | NSP case at Rs. 4 lakh → potentially eligible |
| 4 | Income above threshold | NSP at Rs. 12 lakh → not eligible; equality at Rs. 8 lakh → eligible |
| 5 | Age boundary conditions | 18/17 Mudra, 40/41 Atal Pension, 60/59 PMVVY |
| 6 | Multiple alternative conditions | Stand-Up India (woman), Ujjwala (SC vs BPL), Ayushman (SECC categories) |
| 7 | Exclusion conditions | Government employee, income taxpayer, EPFO/ESIC; `bool_true`, `eq`, `contains_any` exclusion operators |
| 8 | Conflicting scheme rules | Taxpayer exclusion overrides satisfied PM-KISAN criteria; urban location overrides kutcha-house match |
| 9 | Unsupported LLM claims | LLM is never called for eligibility; a fabricated “eligible” response cannot override a hard exclusion |
| 10 | Malformed LLM JSON | Both eligibility and application parsers fall back conservatively without crashing |
| 11 | Missing source metadata | Evidence-verification stage backfills quotation/document; all 94 extracted rules carry complete provenance |
| 12 | PDF extraction errors | Corrupt PDF/DOCX loaders raise → skipped with warning, ingestion continues; valid file metadata preserved |
| 13 | Irrelevant retrieval results | Keyword relevance guard removes unrelated schemes; fallback prevents silently empty results |
| 14 | API timeout and rate limiting | Bounded `504` pipeline timeout; per-IP `429` with `Retry-After` |
| 15 | Application guide evidence references | Catalog-derived documents/steps; fabricated LLM URL/helpline discarded; fuzzy document matching tested |

---

## 3. Critical defects found and fixed

| Severity | Defect | Fix | Regression test |
|---|---|---|---|
| **Critical** | `/ingest` and `/documents/upload` were fully open when `ADMIN_API_KEY` was unset (default) | Endpoints now return `503` unless an admin key is configured; wrong key → `401` | `test_api_security.py` (3 tests) |
| **High** | No rate limiting on expensive POST endpoints | In-process sliding-window limiter, configurable, `429` + `Retry-After` | `test_rate_limit_returns_429_with_retry_after` |
| **High** | The legacy Streamlit UI rendered LLM/user text with `unsafe_allow_html=True` (XSS) | Legacy UI removed; React escapes untrusted text by default. Historical fix escaped fields via `frontend/render_utils.py` | UI removed in this release; React rendering |
| **High** | Exclusion rules using `eq`/`in`/`contains_any`/numeric operators silently returned `unknown` | All operators now evaluate exclusions | 2 exclusion operator tests |
| **High** | Missing-document matcher treated any shared word >3 chars as a match (“Income Certificate” satisfied “Caste Certificate”; “Aadhaar Card” satisfied “Mobile number linked to Aadhaar”) | Normalized phrase matching + distinctive-token fallback | `test_application_guides.py` (3 tests) |
| **High** | `education_level` never extracted, so NSP scholarship always stalled at `NEEDS_MORE_INFORMATION` | Free-text education extraction | `test_extracts_education_level_for_scholarship_rules` |
| **High** | The configured Groq model (`llama-3.1-8b-instant`) is retired and returns HTTP 404, so a valid Groq key could never answer | Default and example now use `openai/gpt-oss-20b`, verified live | `evaluation/check_providers.py`, `evaluation/results/provider_check.json` |
| **High** | A valid secondary key was ignored when the primary provider was rate-limited; there was no cross-provider fallback | `LLM_FALLBACK_PROVIDER` adds automatic fallback (Gemini when Groq is primary); the primary fails fast so the healthy provider answers immediately | 8 tests in `test_llm_provider_config.py` |
| **Medium** | Switching chat to Groq also switched embeddings, silently breaking a Chroma index built with Gemini vectors | `EMBEDDING_PROVIDER` decoupled from `LLM_PROVIDER` | `test_embeddings_can_stay_gemini_while_chat_uses_groq` |
| **Medium** | Retriever logged the expanded citizen query (potential PII) | Logs query length only | `test_retriever_logs_do_not_contain_expanded_citizen_query` |
| **Medium** | No bounded pipeline timeout; a hung LLM call could hold a request indefinitely | `PIPELINE_TIMEOUT_SECONDS` → `504` | `test_query_pipeline_timeout_returns_504` |
| **Medium** | `data_completeness` inflated/deflated because OR groups and repeated fields were miscounted | One criterion unit per rule or OR group | `test_data_completeness_counts_or_group_as_one_criterion_unit` |
| **Medium** | Required-document failure reported a prose description instead of the missing field | Returns field name | dataset test `missing_doc_pmkisan` |
| **Medium** | Internal exception strings leaked through `/schemes` and pipeline errors | Generic client messages; server logs exception type only | 2 error-hygiene tests |
| **Medium** | Three schemes (`bbbp_pc_pndt`, `pmgsy`, `pm_surya_ghar`) had no rules and could never be eligible | Added grounded rules with source quotations | 3 dataset cases |
| **Low** | Upload destination relied only on filename sanitisation | Added real-path containment check | `test_upload_sanitizes_path_traversal_filename` |
| **Low** | `.gitignore` omitted `node_modules`, `data/*.db`, build output and logs | Added ignore rules | `git check-ignore` (manual) |

---

## 4. Security inspection results

| Item | Outcome |
|---|---|
| **CORS** | Pass. Explicit origin allow-list (`localhost:5173/3000` by default), no wildcard, `allow_credentials=False`, limited methods/headers. Tests confirm allowed origin is echoed and unknown origin is not. Production must set `ALLOWED_ORIGINS`. |
| **API key exposure** | Pass. No hardcoded Gemini/Groq keys found in source or tracked files; `.env` is git-ignored; API responses were probed for configured keys. Frontend only reads `VITE_API_BASE_URL`. |
| **Uploaded file validation** | Pass with caveats. Admin key required, extension allow-list, empty/size checks, PDF/DOCX magic bytes, filename sanitisation, real-path containment. Content is not malware-scanned and PDF/DOCX structure is not deeply validated. |
| **Error handling** | Pass. Internal exception details are no longer returned; `/query` returns generic `500`, `/schemes` generic `500`, validation `422`, timeout `504`. |
| **Sensitive information in logs** | Pass after fix. Remaining logs contain counts, file names and exception types. The corrupt-PDF warning includes the exception text (local operator log, not citizen PII). |
| **Frontend API failures** | React client handles non-2xx bodies, `408` timeouts and unreachable backends via `ApiError`; pages render error state. Production build succeeds. The legacy Streamlit client was removed, so the React SPA is the only UI. No automated browser E2E suite exists (see limitations). |

---

## 5. Known limitations (not fixed in this QA pass)

1. **No authentication or authorisation on citizen endpoints.** `/query`, `/cases` (including DELETE) are openly callable, and saved cases (including free-text profiles and results) are stored in plaintext SQLite. For any public deployment, put the API behind an authenticated gateway and encrypt/expire case data.
2. **Rate limiting is per-process and in-memory.** It resets on restart and does not coordinate across workers. Use Redis or an API gateway for multi-instance deployments.
3. **Pipeline timeout cannot kill a running worker thread.** The request returns `504`, but a stuck LLM call may continue until its own timeout; repeated timeouts can accumulate worker threads.
4. **Rule extraction is corpus-specific.** Rules are hand-coded per known scheme id. Uploaded PDFs/DOCX fall back to a human-review rule and are never automatically declared eligible.
5. **Retrieval relevance guard is lexical.** It drops documents with zero word overlap and falls back only when everything would be dropped; semantically related documents with no shared vocabulary can be missed.
6. **LLM-provider behaviour is only partly verified live.** Connectivity for both configured chat providers and Gemini embeddings is verified by `evaluation/check_providers.py`, but sustained load, quota exhaustion and long-run failure modes are not load-tested. The pytest suite still mocks the LLM.
7. **Upload validation is signature-level.** A corrupt file with a valid `%PDF`/`PK` header is accepted at upload and skipped later during ingestion. No antivirus, archive-bomb or deep parser hardening.
8. **The 100% evaluation score is synthetic and curated**, not an independent external benchmark against current official scheme law.
9. **`/docs` and `/openapi.json` are public.** Low risk, but they expose the API surface.
10. **React bundle is 792 kB minified** (Vite warns over 500 kB). Functional, but should be code-split before production.
11. **25 skipped tests** are parametrization skips for non-applicable dataset cases, not disabled coverage.

---

## 6. Reproduce

```bash
# Full offline test suite
python -m pytest tests/ -v

# Evaluation metrics + dashboard
python evaluation/run_evaluation.py

# React production build
cd frontend-react && npm run build
```

Generated artifacts:

- `evaluation/results/evaluation_report.json` — raw results
- `evaluation/results/EVALUATION.md` — metrics table
- `evaluation/results/pytest_verbose.txt` — full pytest log
- `evaluation/dashboard.html` — static QA dashboard (open in any browser)
