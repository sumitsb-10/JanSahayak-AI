# Homingo submission-form description

Copy the version that fits the form. All versions describe only implemented and tested features. Replace bracketed placeholders with your own details.

---

## Short version (≈50 words)

JanSahayak AI is a citizen-facing welfare-scheme navigator. It turns a plain-language household profile into evidence-backed eligibility verdicts, document checklists and application guides. A deterministic Python engine makes the decision; an LLM only retrieves and explains. Built with React, FastAPI, LangGraph, ChromaDB, Groq and Gemini.

---

## Medium version (≈180 words)

**Problem:** Citizens often qualify for welfare schemes but cannot find the right scheme, decode its rules, or assemble the required documents. The information is spread across dense PDFs, separate portals and local offices.

**Solution:** JanSahayak AI guides a citizen through a short profile, retrieves relevant schemes from an indexed corpus, and returns a verdict for each scheme: potentially eligible, not eligible, needs more information, or requires human review. Every result is traceable to a specific rule with the source document, page, section and a verbatim quotation.

**What makes it different:** The LLM never makes the final eligibility decision. A deterministic Python engine evaluates typed rules, so verdicts are reproducible and testable. The app also produces a document-readiness checklist and a grounded application guide with official links and human-verification warnings.

**Built with:** React, TypeScript, FastAPI, LangGraph, ChromaDB, Groq GPT-OSS-20B (primary), Gemini 3.5 Flash (fallback) and Gemini embeddings.

**Validation:** 165 tests passing, 29/29 labelled verdicts correct, 94/94 rules with complete and verbatim provenance.

---

## Long version (form-ready, ≈550 words)

**Project name:** JanSahayak AI

**Track:** Automation

**Problem statement:** B2 — AI for the Government Office

**One-line pitch:** A citizen-facing welfare-scheme navigator that produces deterministic, source-grounded eligibility verdicts and a practical application plan.

### The problem

Government welfare schemes are numerous, but the citizen experience is fragmented. Eligibility rules are buried in long guideline documents, written in administrative language, and split across ministries and portals. A household may be eligible and still fail to apply because it does not know which scheme applies, which document is missing, or why a previous application was rejected. Community helpers and Common Service Centre operators face the same problem at scale, repeating manual searches for every household.

### The solution

JanSahayak AI converts a plain-language description and a short structured profile into:

1. a ranked set of relevant schemes;
2. a deterministic verdict per scheme;
3. criterion-level evidence with a verbatim source quotation;
4. a document-readiness checklist;
5. a grounded, step-by-step application guide;
6. a plain-language summary for the citizen.

The product has eight workflow screens: Dashboard, Citizen Profile, Scheme Discovery, Eligibility Results, Evidence Explorer, Document Readiness, Application Guide and My Cases.

### How it works

A seven-stage LangGraph pipeline runs behind a FastAPI backend:

`validate profile → retrieve schemes → evaluate rules → verify evidence → prepare applications → route human review → generate report`

The LLM is used for language work: query expansion, application-guide extraction where catalog data is unavailable, and the final explanation. The eligibility verdict itself is produced by a deterministic Python engine over typed rules. The engine supports inclusive boundaries, AND/OR pathways, exclusions, missing-field detection and data-completeness scoring. It returns one of four statuses: `POTENTIALLY_ELIGIBLE`, `NOT_ELIGIBLE`, `NEEDS_MORE_INFORMATION` or `REQUIRES_HUMAN_REVIEW`.

The corpus currently covers 19 major central schemes, indexed as 66 ChromaDB chunks with 94 structured rules. Every rule carries its source document, page, section and a verbatim quotation; the verification stage re-checks those references. The UI exposes them through the Evidence Explorer instead of hiding them behind a summary.

Groq GPT-OSS-20B is the primary chat provider; Gemini 3.5 Flash is an automatic fallback. Gemini embeddings keep the vector index stable when the chat provider changes.

### What is implemented

- React 19 + TypeScript + Vite + Tailwind frontend, built and screenshotted.
- FastAPI API with validation, CORS, per-IP rate limiting, admin-key gate, upload checks and a bounded 120-second pipeline timeout.
- SQLite case storage, opt-in per assessment.
- Provider health-check CLI that never prints keys.
- 165 passing tests and a 29-case evaluation harness.

### Validation

| Check | Result |
|---|---|
| pytest | 165 passed, 0 failed, 25 intentional skips |
| Labelled verdicts | 29/29 correct |
| Rule metadata | 94/94 complete |
| Verbatim quotations | 94/94 grounded |
| Evidence references | 94/94 complete |
| Live providers | Groq chat, Gemini chat, Gemini embeddings all OK |

The 29/29 result is a consistency measure on a synthetic dataset authored against the same 19-scheme corpus. It is not a claim of generalisation to all government schemes.

### Impact

For citizens, the product reduces guesswork and repeated visits: they leave with a scheme shortlist, a document checklist and an application path. For community helpers, it provides a repeatable intake and explanation workflow. For administrators, it provides criterion-level traceability instead of an opaque answer. The same evidence trail supports both the citizen and the caseworker.

### Limitations

The corpus is a 19-scheme demo, not national coverage. The UI is English-only. Scanned PDFs without a text layer are not OCR'd. There is no authentication, multi-tenancy or encryption at rest, so the current build is suitable for a local demo rather than a public multi-user service. The product guides applications; it does not submit them to government portals.

### Links

- Repository: [your repository URL]
- Demo video: [your video URL]
- Screenshots: `submission/screenshots/`
- Architecture: `submission/diagrams/architecture.png`

**Team:** [your name / team name]

---

## 30-second judge answer

> “JanSahayak AI is a working multi-agent prototype for welfare-scheme discovery. The citizen answers a short profile; the system retrieves schemes, evaluates typed rules deterministically, and shows a verdict with a verbatim source quotation, a document checklist and an application guide. The LLM never makes the eligibility decision. We have 165 passing tests, 29/29 labelled verdicts and 94/94 rules with complete provenance. It is a demo on 19 schemes — not a government deployment.”
