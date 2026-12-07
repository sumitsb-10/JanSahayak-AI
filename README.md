# JanSahayak AI

**Citizen-facing welfare-scheme intelligence with deterministic eligibility checks and source-grounded evidence.**

Submission for **Homingo Hack Days Edition 01** — Track: **Automation** — Problem **B2: AI for the Government Office**.

> JanSahayak AI is an independent civic-tech prototype. It is **not affiliated with, endorsed by, or approved by** any government body. It prepares guidance; final eligibility is always decided by the responsible government office.

![JanSahayak AI landing page](submission/screenshots/01-landing.png)

---

## 1. The real-world problem

India runs hundreds of welfare schemes across ministries and states. A citizen who is eligible for support often cannot find out which schemes apply, what documents are required, or why an application was rejected. The information exists, but it is scattered across long policy PDFs, departmental portals, and local offices.

### Limitations of the manual process

| Limitation | Consequence for the citizen |
|---|---|
| Rules are buried in dense guideline PDFs | People cannot tell which criteria apply to them |
| Criteria use legal and administrative language | Age, income, land, category and exclusion rules are easy to misread |
| Information is spread across many portals | Citizens repeat the same search for every scheme |
| Document requirements differ by scheme | Applications are rejected for missing paperwork |
| No explanation of a negative decision | People cannot tell whether to re-apply or appeal |
| Access depends on a visit to an office or CSC | Travel, queues and opportunity cost |
| Local interpretation varies | Two households in similar situations can get different answers |
| No audit trail | Officials and citizens cannot inspect which rule produced a result |

### Who this is for

- Small and marginal farmers
- Low-income rural and urban households
- Students from low-income families
- Women-headed households and mothers
- Senior citizens
- Unorganised-sector and daily-wage workers
- Community helpers, students and CSC operators assisting citizens

The product is designed to be understood by a citizen with no prior knowledge of scheme names or government terminology.

---

## 2. The proposed solution

JanSahayak AI turns a plain-language description and a short structured profile into:

1. **Relevant schemes** retrieved from an indexed knowledge base.
2. **A deterministic eligibility verdict** per scheme, with one of four statuses.
3. **Criterion-level evidence** — the citizen fact, the scheme requirement, and a verbatim quotation from the source document.
4. **A document-readiness checklist** showing what the citizen already has and what is missing.
5. **A grounded application guide** with steps, official URL, helpline and human-verification warnings.
6. **A plain-language summary** that explains the outcome without legal jargon.

The LLM is used for language work (query expansion, application-guide extraction for unseen documents, summaries). It **never makes the final eligibility decision** — that is done by a deterministic Python engine.

### What is actually implemented

| Capability | Status |
|---|---|
| 7-stage LangGraph pipeline | Implemented and tested |
| Deterministic eligibility engine with 4 statuses | Implemented and tested |
| 19 indexed schemes / 66 vector chunks / 94 rules | Implemented (demo corpus) |
| Rule-level provenance: document, page, section, quotation | Implemented; 94/94 rules complete |
| Evidence explorer UI | Implemented |
| Document readiness checklist | Implemented |
| Application guides with verified URLs / helplines | Implemented |
| Saved cases (SQLite, optional) | Implemented |
| Groq primary + Gemini automatic fallback | Implemented and live-checked |
| API keys, rate limiting, bounded timeout, admin gate | Implemented and tested |
| React SPA (8 workflow pages) | Implemented, built and screenshotted |
| Automated test suite | 165 passed, 25 skipped |
| Labelled evaluation harness | 29/29 expected verdicts |

What is **not** implemented: automatic submission to government portals, authentication/user accounts, OCR for scanned PDFs, Indic-language UI, and nationwide scheme coverage.

---

## 3. Live product workflow

The React frontend has eight workflow screens:

`Dashboard → Citizen Profile → Scheme Discovery → Eligibility Results → Evidence Explorer → Document Readiness → Application Guide → My Cases`

| Screen | Purpose | Screenshot |
|---|---|---|
| Citizen Profile | 4-step guided profile; only eligibility-relevant fields | [Profile](submission/screenshots/05-profile-step4.png) |
| Eligibility Results | Verdicts grouped by status, data completeness, matched criteria and gaps | [Results](submission/screenshots/06-eligibility-results.png) |
| Evidence Explorer | Every criterion with citizen value, requirement and source quotation | [Evidence](submission/screenshots/07-evidence-explorer.png) |
| Document Readiness | Required vs available documents, per eligible scheme | [Documents](submission/screenshots/08-document-readiness.png) |
| Application Guide | Ordered steps, official portal, helpline, warnings | [Guide](submission/screenshots/09-application-guide.png) |

![Eligibility results](submission/screenshots/06-eligibility-results.png)

The example above is a real run for a 40-year-old small farmer in rural Maharashtra with 2 acres of cultivable land, Aadhaar, a bank account and land records. It returns two potentially eligible schemes (MGNREGS and PM-KISAN), one needs-more-information result, and two not-eligible results with explicit disqualifiers.

---

## 4. System architecture

![Architecture diagram](submission/diagrams/architecture.png)

Editable source: [`submission/diagrams/architecture.svg`](submission/diagrams/architecture.svg)

### Layers

| Layer | Responsibility |
|---|---|
| React SPA | Citizen-facing workflow, profile capture, evidence and guide rendering |
| FastAPI backend | REST API, validation, CORS, rate limiting, admin gate, timeouts |
| LangGraph pipeline | Seven-stage orchestration with shared typed state |
| Decision and grounding | Deterministic rule engine, curated rule extraction, evidence verification, catalog guides |
| Knowledge and providers | ChromaDB index, scheme corpus, SQLite cases, Groq/Gemini |
| Quality gates | pytest suite, evaluation harness, Playwright screenshots |

### Multi-agent workflow (7 stages)

```
START
  → validate_profile      normalise profile, never invent missing values
  → retrieve_schemes      expand query, top-k retrieval from ChromaDB (k=5)
  → evaluate_rules        deterministic Python rule evaluation
  → verify_evidence       attach/check document, page, section, quotation
  → prepare_applications  grounded documents and ordered steps
  → route_human_review    flag results needing officer verification
  → generate_report       plain-language citizen summary
  → END
```

Each stage is a LangGraph node in `agents/pipeline.py`. The pipeline is invoked by `POST /query` and is wrapped in a bounded executor so a slow provider cannot hold a request indefinitely.

### Deterministic eligibility engine

`agents/eligibility_engine.py` evaluates typed rules against the normalised profile. It never asks an LLM for a verdict.

| Status | Meaning |
|---|---|
| `POTENTIALLY_ELIGIBLE` | All evaluated core criteria matched |
| `NOT_ELIGIBLE` | A mandatory criterion or exclusion failed |
| `NEEDS_MORE_INFORMATION` | A mandatory field is missing; the UI lists it |
| `REQUIRES_HUMAN_REVIEW` | A matched rule needs document/field verification by an officer |

Supporting logic includes inclusive numeric boundaries, AND/OR pathway groups, exclusion rules, missing-field detection, data-completeness scoring and confidence. This makes results reproducible and independently testable.

### Evidence-grounding mechanism

Rules are structured objects, not free text. Each carries:

- `source_document`
- `page_number` and `section_heading`
- a **verbatim `supporting_quotation`** from the scheme text
- the field, operator, value and rule type
- optional `requires_human_verification`

The verification stage re-checks that the quotation exists in the source and attaches criterion-level evidence to each result. The Evaluation harness measures **94/94 rules with complete metadata, 94/94 with verbatim quotations, and 94/94 with complete evidence references**. The UI exposes this through the Evidence Explorer rather than hiding it behind a summary.

### Reliability controls

- **Provider fallback:** Groq is primary (`openai/gpt-oss-20b`); Gemini is the automatic fallback. A primary failure yields to the healthy provider.
- **Fast primary:** when a fallback exists, the primary runs with `max_retries=0` so a failing provider does not block on hidden retries.
- **Bounded pipeline:** `PIPELINE_TIMEOUT_SECONDS=120`; expired work returns HTTP `504`.
- **Rate limiting:** per-IP sliding window on expensive POST endpoints (`429` + `Retry-After`).
- **Admin gate:** `/ingest` and `/documents/upload` return `503` unless `ADMIN_API_KEY` is configured; wrong key returns `401`.
- **Upload safety:** extension allow-list, size cap, filename sanitisation and real-path containment.
- **No secret exposure:** API keys stay server-side in `.env`; the browser never receives them.

---

## 5. Technology stack

| Area | Technology |
|---|---|
| Orchestration | LangGraph 0.4.8 |
| LLM framework | LangChain 0.3.26 |
| Chat providers | Groq (`openai/gpt-oss-20b`) primary; Google Gemini 3.5 Flash fallback |
| Embeddings | Google Gemini `gemini-embedding-001` (3072-dim) |
| Vector store | ChromaDB (`langchain-chroma`) |
| Backend | FastAPI, Pydantic v2, Uvicorn |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, React Router, Recharts, Lucide |
| Case storage | SQLite |
| Document processing | pypdf, python-docx |
| Testing | pytest, FastAPI TestClient, Playwright (screenshots) |
| Runtime tested | Python 3.13.3 on Windows 11; Node 24.15.0 |

---

## 6. Repository layout

```
Government Scheme Eligibility Navigator/
├── agents/                 # pipeline, retrieval, rules, deterministic engine, guides
├── backend/                # FastAPI app, models, case store, rate limit, catalog
├── data/                   # scheme corpus, Chroma index, SQLite cases
├── evaluation/             # labelled dataset, harness, provider check, results
├── frontend-react/         # the only frontend (React + Vite)
├── ingestion/              # corpus ingestion into ChromaDB
├── submission/             # pitch deck, demo script, disclosure, screenshots, diagrams
├── tests/                  # pytest suite
├── config.py               # environment-driven configuration
├── run_backend.py          # backend entry point
└── requirements.txt
```

The legacy Streamlit frontend has been removed. `frontend-react/` is the supported and only UI.

---

## 7. Setup for public use

### Prerequisites

- Python 3.11+ (tested on 3.13)
- Node.js 20+ (tested on 24)
- A free Groq API key and/or a Gemini API key
- Windows, macOS or Linux

### 1. Backend

```bash
git clone <your-repository-url>
cd "Government Scheme Eligibility Navigator"

python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env        # Windows
# cp .env.example .env        # macOS / Linux
```

Edit `.env` and add your keys:

```env
GOOGLE_API_KEY=your_gemini_key
GROQ_API_KEY=your_groq_key
LLM_PROVIDER=groq
LLM_FALLBACK_PROVIDER=gemini
EMBEDDING_PROVIDER=gemini
GROQ_MODEL=openai/gpt-oss-20b
```

If you only have a Groq key, install `sentence-transformers`, set
`EMBEDDING_PROVIDER=local`, and re-run ingestion. The default Gemini embeddings
require `GOOGLE_API_KEY`.

Build the vector index (required once, and again if you change `EMBEDDING_PROVIDER`):

```bash
python ingestion/ingest.py
```

Start the API:

```bash
python run_backend.py
```

Check it:

```bash
curl http://localhost:8000/health
# {"status":"ok","version":"1.1.0","indexed_schemes":66}
```

Interactive API docs: <http://localhost:8000/docs>

### 2. Frontend (React only)

In a second terminal:

```bash
cd frontend-react
npm install
npm run dev
```

Open <http://localhost:5173>.

For a production-style preview:

```bash
npm run build
npm run preview
```

`vite preview` serves on port `4173`; add it to `ALLOWED_ORIGINS` before using it:

```env
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173
```

Restart the backend after changing `.env`.

If your API is not on `localhost:8000`, set `VITE_API_BASE_URL` before starting or building the frontend:

```bash
VITE_API_BASE_URL=http://localhost:8000 npm run dev
```

### 3. Verify both provider keys

```bash
python evaluation/check_providers.py
```

This makes real, opt-in API calls and never prints keys. Use `--provider groq --no-embeddings` for a quick chat-only check.

### 4. Run the tests and evaluation

```bash
python -m pytest tests/ -q
python evaluation/run_evaluation.py
```

---

## 8. API documentation

Base URL: `http://localhost:8000`. Full OpenAPI schema at `/docs`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | — | Liveness, version, indexed chunk count |
| POST | `/query` | — | Run the full 7-stage pipeline |
| GET | `/schemes` | — | List indexed schemes with catalog metadata |
| GET | `/schemes/{scheme_id}` | — | Full scheme detail |
| GET | `/cases` | — | List saved cases |
| POST | `/cases` | — | Save a case explicitly |
| GET | `/cases/{case_id}` | — | Read a saved case |
| DELETE | `/cases/{case_id}` | — | Delete a saved case |
| POST | `/documents/upload` | `X-Admin-Key` | Upload a PDF/DOCX scheme document |
| POST | `/ingest` | `X-Admin-Key` | Re-ingest the corpus |

### `POST /query`

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "description": "I am a 40-year-old farmer with 2 acres of cultivable land in rural Maharashtra. My family income is below Rs. 1 lakh. I have Aadhaar, a bank account and land records.",
    "save_case": false
  }'
```

Optional fields: `profile` (structured citizen profile), `case_title`.

Response shape:

```json
{
  "plain_summary": "…",
  "eligible_scheme_count": 2,
  "scheme_titles": ["…"],
  "application_guides": [
    {
      "scheme_id": "pm_kisan",
      "required_documents": ["…"],
      "missing_documents": ["…"],
      "application_steps": ["…"],
      "apply_url": "https://…",
      "verified_url": true,
      "helpline": "…",
      "human_verification_warnings": ["…"]
    }
  ],
  "eligibility_results": [
    {
      "scheme_id": "pm_kisan",
      "status": "POTENTIALLY_ELIGIBLE",
      "eligible": true,
      "confidence": "medium",
      "matched_criteria": ["…"],
      "disqualifiers": ["…"],
      "missing_information": ["…"],
      "data_completeness": 100,
      "criteria_evidence": [
        {
          "criterion_id": "…",
          "citizen_info": "…",
          "scheme_requirement": "…",
          "status": "matched",
          "source_quotation": "…",
          "document_name": "…",
          "page_number": 1,
          "section_heading": "Eligibility Criteria"
        }
      ]
    }
  ],
  "case_id": "…",
  "requires_human_review": false
}
```

### Error behaviour

| Code | Meaning |
|---|---|
| `422` | Request validation failed (e.g. description shorter than 10 characters) |
| `429` | Per-IP rate limit exceeded; `Retry-After` is set |
| `503` | Admin endpoint called while `ADMIN_API_KEY` is unset |
| `504` | Pipeline exceeded `PIPELINE_TIMEOUT_SECONDS` |

---

## 9. Testing and evaluation

All numbers below were produced in this repository on **2026-12-07**. They are measurements, not projections.

| Check | Result | Evidence |
|---|---|---|
| pytest | **165 passed, 0 failed, 25 skipped** (7.82 s) | `evaluation/results/pytest_verbose.txt` |
| Eligibility verdicts | **29/29 correct** on 29 labelled scenarios | `evaluation/results/evaluation_report.json` |
| Rule metadata completeness | **94/94** | `evaluation/results/EVALUATION.md` |
| Verbatim quotation grounding | **94/94** | `evaluation/results/EVALUATION.md` |
| Evidence reference completeness | **94/94** | `evaluation/results/EVALUATION.md` |
| Live provider check | Groq chat OK; Gemini chat OK; Gemini embeddings OK (3072 dims) | `evaluation/results/provider_check.json` |
| Production build | Succeeded (Vite chunk-size warning only) | console output |

The 25 skips are intentional parametrization skips: the missing-information detector test applies only to dataset cases that expect `NEEDS_MORE_INFORMATION`.

### Honest qualification

- The 100% verdict accuracy is on a **29-case synthetic dataset authored against the same 19-scheme demo corpus** that the deterministic rules encode. It is a consistency/regression measure, not an independent generalisation estimate.
- The recorded API latency (~10 ms mean) uses FastAPI's local TestClient with the pipeline mocked; it is not provider latency.
- A real end-to-end farmer request was measured at **5.8 s** with Groq primary on this development machine. Latency varies with provider load and network. Gemini was measured between ~9 s and ~90 s on the same machine, which is why Groq is primary and the request has a bounded timeout.
- No load test, penetration test or accessibility audit has been performed.

---

## 10. Privacy and responsible AI

### Data handling

- No user accounts, cookies for tracking, analytics or telemetry.
- The browser sends only the description/profile needed for the requested assessment.
- Saved cases are **opt-in** (`save_case`) and stored locally in `data/cases.db` on the machine running the backend. Cases can be deleted through the API/UI.
- API keys live in the server-side `.env` and are never sent to the browser.
- Uploaded scheme documents are stored under `data/scheme_docs/` and are not publicly served.

### Responsible AI

- **The LLM does not decide eligibility.** The deterministic engine produces the verdict from typed rules; this is auditable and testable.
- **Every rule is source-grounded.** Document, page, section and a verbatim quotation are attached and verified.
- **Missing information is surfaced, not guessed.** The engine does not invent profile values. Uncertain cases become `NEEDS_MORE_INFORMATION` or `REQUIRES_HUMAN_REVIEW`.
- **Human authority is explicit.** Guides warn that final eligibility, Aadhaar e-KYC and field verification are completed by designated officials.
- **No fabricated official channels.** Unverified LLM URLs are discarded; only catalog-derived `https://` URLs are marked verified.
- **Clear non-affiliation.** The product states that it is independent and not government-approved.

### Security controls implemented

CORS allow-list, per-IP rate limiting, admin-key gate, upload type/size/path checks, bounded pipeline timeout, generic client error messages, and no secret exposure. See `QA_REPORT.md` for the security review and regression tests.

### Known privacy limitations

The demo has no authentication or per-user isolation. `data/cases.db` is not encrypted at rest. Do not enter real Aadhaar numbers, bank credentials or other sensitive identifiers into a public deployment. A production version would need authentication, encryption, retention policy and a formal DPIA.

---

## 11. Known limitations

1. **Demo corpus, not national coverage.** 19 schemes are indexed. Many central and state schemes are absent.
2. **Synthetic evaluation.** The 29-case dataset is authored against the same corpus; independent field validation is still required.
3. **English only.** The UI and generated explanations are English. Indic-language support is future work.
4. **No OCR.** Scanned PDFs without a text layer are skipped by ingestion.
5. **No authentication or multi-tenancy.** Suitable for a local demo, not a public multi-user service.
6. **Unencrypted local case storage.** See privacy limitations above.
7. **No automatic government submission.** The product guides the citizen; it does not file applications.
8. **State-specific rules are limited.** The corpus focuses on major central schemes.
9. **Provider dependence.** Answers require a working Groq or Gemini key; free-tier quotas and latency vary.
10. **Single-process rate limiter.** It is in-memory and resets on restart; a distributed deployment needs shared state.
11. **Frontend bundle size.** The production bundle is ~793 kB before gzip (230 kB gzipped); code-splitting is future work.
12. **No license file.** Add one before publishing the repository.

---

## 12. Submission package

| Deliverable | File |
|---|---|
| Six-slide pitch deck outline | [`submission/PITCH_DECK.md`](submission/PITCH_DECK.md) |
| Two-minute demonstration script | [`submission/DEMO_SCRIPT.md`](submission/DEMO_SCRIPT.md) |
| Homingo submission-form description | [`submission/PROJECT_DESCRIPTION.md`](submission/PROJECT_DESCRIPTION.md) |
| AI tools, APIs and libraries disclosure | [`submission/AI_DISCLOSURE.md`](submission/AI_DISCLOSURE.md) |
| Architecture diagram | [`submission/diagrams/architecture.png`](submission/diagrams/architecture.png) |
| Screenshot gallery | [`submission/screenshots/`](submission/screenshots/) |
| QA report | [`QA_REPORT.md`](QA_REPORT.md) |

---

## 13. Attribution and contact

Scheme information is paraphrased from public government scheme guidelines and is stored with source quotations in `data/sample_schemes.py`. JanSahayak AI is an independent prototype built for a hackathon; it is not a government service.

Before relying on any result, verify it on the official portal linked in the application guide or at a Common Service Centre.
