# AI tools, APIs and libraries disclosure

This file lists every AI tool and software dependency used to build, test or run JanSahayak AI. It is written for judges and reviewers who need to separate **runtime AI** from **development assistance**.

---

## 1. Runtime AI services

These are called by the application when a citizen runs an assessment. Keys are server-side only.

| Provider | Model | Role | Where it is used |
|---|---|---|---|
| Groq | `openai/gpt-oss-20b` | Primary chat model | Retrieval query expansion, application-guide extraction for unseen documents, plain-language explainer |
| Google Gemini | `gemini-3.5-flash` | Automatic fallback chat model | Same language tasks when Groq raises, is rate-limited or times out |
| Google Gemini | `gemini-embedding-001` | Embedding model (3072 dimensions) | Building and querying the ChromaDB scheme index |

**What is sent to these providers:** the citizen description/profile fields needed for the request, retrieved scheme text, and prompts. API keys are not sent to the browser and are not logged by the application.

**What the runtime AI does not do:** it does not make the final eligibility decision. That is performed by `agents/eligibility_engine.py`, a deterministic Python engine over typed rules.

**Fallback behaviour:** when `LLM_FALLBACK_PROVIDER` is set, the primary provider runs with `max_retries=0`; a failure yields to the healthy provider instead of blocking on hidden retries. Groq is primary in the demo configuration and Gemini is the fallback.

**Verification:** `python evaluation/check_providers.py` makes real, opt-in calls to each configured provider and never prints keys. The latest check passed Groq chat, Gemini chat and Gemini embeddings.

**No other runtime AI services are used.** There are no government APIs, no third-party user-tracking services and no external analytics.

---

## 2. AI coding assistance

| Tool | Model | How it was used |
|---|---|---|
| OpenCode | DeepSeek V4.1 Flash Free | Repository inspection, code review, bug diagnosis, implementation of fixes, test authoring, QA runs, documentation drafting, screenshot automation, diagram generation and evaluation reporting |

The assistant ran commands locally in the repository (pytest, evaluation harness, provider checks, builds and Playwright). Its outputs were reviewed by the developer before being accepted. It did not have access to external user data.

**Specific work performed with AI assistance**

- Reviewed and hardened the API, rule engine, evidence verification and frontend.
- Added provider fallback and embedding-provider decoupling.
- Authored regression tests for provider configuration, security and evaluation behaviour.
- Wrote and ran the screenshot capture script and the architecture diagram generator.
- Drafted this submission package and the QA report from measured results.
- Identified and fixed a Chromium form-submission bug where the profile wizard's step transition could auto-submit with stale state.

**What the AI did not do**

- It did not invent government partnerships, approvals, users, deployments or national statistics.
- It did not generate the product screenshots: they are Playwright captures of the running application.
- It did not generate the architecture diagram as an image model: the SVG is hand-authored code, rendered to PNG.
- It is not part of the runtime eligibility decision.

---

## 3. Data and content provenance

- **Scheme corpus:** 19 major central government schemes, paraphrased from public scheme guidelines and stored in `data/sample_schemes.py`. Each rule carries a source quotation, document name, page and section.
- **No government database or API** was accessed. Official URLs are linked for the citizen; they are not integrations.
- **No real citizen data** was used for development, screenshots, tests or evaluation. The demo profile is synthetic.
- **Evaluation dataset:** 29 labelled synthetic scenarios created for regression/consistency testing against the same 19-scheme corpus. It is not a field dataset.
- The saved-case database used during screenshots contained only synthetic demo profiles.

---

## 4. Software libraries and frameworks

### Backend, AI and data

| Library | Version | Purpose |
|---|---|---|
| Python | 3.13.3 (tested) | Runtime |
| LangGraph | 0.4.8 | 7-stage pipeline orchestration |
| LangChain | 0.3.26 | Prompt, model and output-parser composition |
| langchain-community | 0.3.26 | Community integrations |
| langchain-google-genai | 2.1.5 | Gemini chat and embeddings |
| langchain-groq | 0.3.2 | Groq chat |
| langchain-chroma | 0.2.4 | Chroma vector-store integration |
| ChromaDB | >=1.5.9 | Persistent vector index |
| FastAPI | >=0.112.0 | REST API |
| Uvicorn | >=0.30.0 | ASGI server |
| Pydantic | >=2.8.0 | Request/response validation |
| python-multipart | >=0.0.9 | File upload parsing |
| pypdf | 4.3.1 | PDF text extraction |
| python-docx | 1.1.2 | DOCX text extraction |
| python-dotenv | 1.0.1 | Environment configuration |
| httpx | >=0.27.0 | HTTP client |
| tenacity | >=8.5.0 | Retry utilities |
| pytest | >=8.0 | Test suite |

### Frontend

| Library | Version | Purpose |
|---|---|---|
| React | 19.3.1 | UI |
| React DOM | 19.3.1 | DOM rendering |
| React Router DOM | 7.18.7 | Client-side routing |
| TypeScript | 7.0.2 | Type safety |
| Vite | 8.4.0 | Dev server and production build |
| Tailwind CSS | 4.3.5 | Styling |
| Lucide React | 1.88.0 | Icons |
| Recharts | 3.11.3 | Dashboard charts |
| clsx | 2.1.1 | Conditional class names |
| tailwind-merge | 3.7.3 | Class merging |
| oxlint | 1.94.0 | Linting |

### Tooling

| Tool | Purpose |
|---|---|
| Playwright (Python) | Real browser screenshots of the running app |
| Git | Version control |
| npm | Frontend dependency management |

---

## 5. Human oversight

- The developer chose the architecture, reviewed the code, ran the tests and approved the final claims.
- AI-generated explanations are constrained by prompts that require source quotations, and unverified URLs are discarded.
- The product displays a non-affiliation notice and directs citizens to official portals or a Common Service Centre for final decisions.
- All measured numbers in the README and QA report come from commands run in this repository; they were not estimated by an AI.

---

## 6. Disclosure summary for the submission form

> **AI coding assistance:** OpenCode (DeepSeek V4.1 Flash Free) was used for code review, implementation support, tests, QA, screenshots and documentation.
>
> **Runtime AI:** Groq `openai/gpt-oss-20b` (primary), Google Gemini `gemini-3.5-flash` (fallback) and Gemini `gemini-embedding-001` (embeddings).
>
> **No other AI services, no AI-generated product imagery, no government APIs, no real user data.**
>
> The LLM does not make the eligibility decision; a deterministic Python engine does.
