# JanSahayak AI — six-slide pitch deck

**Homingo Hack Days Edition 01**
Track: **Automation** · Problem: **B2 — AI for the Government Office**

Each slide below gives the headline, the single message the judge should remember, the supporting points, and a visual suggestion. Keep the deck visual: one idea per slide, large text, no paragraph dumps.

---

## Slide 1 — The problem: eligible, but not enrolled

**Headline:** Millions qualify for support they never receive.

**One message:** The barrier is not entitlement. It is finding the rule, proving it, and knowing what to do next.

**On the slide**

- Scheme rules live in long PDFs, separate portals and local offices.
- Citizens must decode age, income, land, category and exclusion rules themselves.
- A missing document or an unexplained rejection can end the process.
- Community helpers repeat the same search for every household.

**Visual:** Split screen — a dense guideline PDF on the left, a confused citizen on the right. Add one line: “Which scheme? Which rule? Which document?”

**Speaker note (20 s):** “A citizen can be fully eligible and still miss the benefit, because the information is fragmented and written for administrators. JanSahayak closes that information gap.”

---

## Slide 2 — The solution: a verifiable eligibility navigator

**Headline:** From a plain-language profile to an evidence-backed action plan.

**One message:** This is not a chatbot that guesses. It retrieves the scheme, evaluates typed rules deterministically, and shows the source.

**On the slide**

1. Describe your household in plain language.
2. Retrieve relevant schemes from an indexed corpus.
3. Evaluate criteria with a deterministic engine.
4. Show the verdict, the evidence and the next steps.

**Differentiators**

- Deterministic verdicts — the LLM never makes the final eligibility decision.
- Criterion-level evidence with a verbatim source quotation.
- Explicit `NEEDS_MORE_INFORMATION` and `REQUIRES_HUMAN_REVIEW` states.
- Document readiness and a grounded application guide, not just a scheme list.

**Visual:** Product screenshot of the results page, annotated with “verdict”, “evidence”, “documents”, “guide”.

---

## Slide 3 — Live product workflow

**Headline:** Eight screens, one continuous citizen journey.

**One message:** The product is built and working end to end, with real screenshots and a real pipeline run.

**On the slide**

`Dashboard → Citizen Profile → Scheme Discovery → Eligibility Results → Evidence Explorer → Document Readiness → Application Guide → My Cases`

**Live example**

- Profile: 40-year-old small farmer, rural Maharashtra, 2 acres, Aadhaar, bank account, land records.
- Result: **2 potentially eligible** schemes (MGNREGS, PM-KISAN), plus one needs-more-information and two not-eligible results with explicit reasons.
- Evidence: every matched criterion expands to the scheme requirement, citizen fact and source quotation.
- Guide: ordered steps, official portal, helpline and human-verification warnings.

**Visual:** Results screenshot with the two eligible cards, then the evidence drawer.

**Speaker note (25 s):** “This is not a mock-up. The screenshot is a real assessment produced by the running stack. The citizen can see why each decision was made and what to bring next.”

---

## Slide 4 — Technical architecture

**Headline:** Seven stages, one auditable decision path.

**One message:** The architecture separates language work from the eligibility decision.

**On the slide**

- **React SPA** → **FastAPI** → **LangGraph 7-stage pipeline**.
- Stages: validate profile → retrieve → evaluate rules → verify evidence → prepare applications → route human review → generate report.
- **Deterministic engine** owns the verdict.
- **Rule extractor + verifier** attaches document, page, section and verbatim quotation.
- **ChromaDB** stores 66 chunks from 19 schemes.
- **Groq GPT-OSS-20B** primary, **Gemini 3.5 Flash** automatic fallback; Gemini embeddings.
- Guardrails: rate limiting, admin key, bounded 120 s timeout, no secret exposure.

**Visual:** The architecture diagram from `submission/diagrams/architecture.png`.

**Speaker note (25 s):** “The LLM helps with language: query expansion, application-guide extraction and the final explanation. The eligibility verdict is Python over typed rules, so it is reproducible and testable.”

---

## Slide 5 — Reliability and evaluation

**Headline:** Measured, not asserted.

**One message:** We tested the parts that usually fail silently: rules, evidence, security and providers.

**On the slide**

| Check | Result |
|---|---|
| pytest | **165 passed**, 0 failed, 25 intentional skips |
| Labelled verdicts | **29/29 correct** |
| Rule metadata | **94/94 complete** |
| Verbatim quotations | **94/94 grounded** |
| Evidence references | **94/94 complete** |
| Live providers | Groq chat OK · Gemini chat OK · Gemini embeddings OK |
| Real end-to-end run | **5.8 s** with Groq primary (this machine) |

**Honest caveat on the slide**

> 29/29 is a consistency result on a 29-case synthetic dataset authored against the same 19-scheme corpus. It is not an independent generalisation claim.

Also list the controls: deterministic decisions, missing-information states, human-review routing, rate limits, admin gate, non-affiliation disclaimer.

**Visual:** Metrics table + small icons for test/evidence/security.

---

## Slide 6 — Impact and future scope

**Headline:** Less guesswork, more completed applications.

**One message:** The same evidence trail that helps a citizen also helps a caseworker audit the decision.

**Potential impact**

- **Citizens:** faster discovery, clearer document checklist, fewer wasted visits.
- **CSC / community helpers:** a repeatable intake and explanation workflow.
- **Administrators:** criterion-level traceability instead of an opaque answer.
- **Trust:** every verdict can be traced to a quoted rule.

**Roadmap**

1. Expand from 19 schemes to central and state catalogues.
2. Add Hindi and regional-language explanations.
3. Add OCR for scanned guidelines.
4. Add authentication, encrypted storage and per-user isolation.
5. Run a field pilot with a CSC or NGO partner (not yet secured).
6. Integrate official APIs only where explicitly authorised.

**Closing line:** “JanSahayak AI does not replace the government office. It makes the citizen arrive prepared, with the right scheme, the right evidence and the right documents.”

**Visual:** Simple three-column impact graphic — citizen / helper / administrator — with the roadmap as a horizontal arrow.

---

## Deck production notes

- Use the real screenshots in `submission/screenshots/`; do not mock up new UI.
- Use the architecture diagram in `submission/diagrams/`.
- Keep the non-affiliation line on the title or closing slide.
- Do not add user counts, government partnerships, approvals or national impact statistics. None exist.
- If time is short, present slides 1, 3, 5 and 6; slides 2 and 4 are the supporting detail.
