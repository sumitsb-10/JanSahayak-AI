# Two-minute live demonstration script

**Demo URL:** <http://localhost:4173> (production preview of the React app)
**Backend:** <http://localhost:8000> · health should show **66 indexed chunks**

This script is written for a 120-second screen recording. Times are targets, not hard cuts. Speak calmly; let the product do the work.

---

## Before you record (2 minutes)

1. Start the backend and frontend:

   ```bash
   python run_backend.py
   cd frontend-react
   npm run preview -- --port 4173
   ```

2. Confirm the backend:

   ```bash
   curl http://localhost:8000/health
   # {"status":"ok","version":"1.1.0","indexed_schemes":66}
   ```

3. Open a **fresh** browser window at <http://localhost:4173> and hard-refresh (`Ctrl+Shift+R`) so the latest build is loaded.

4. Close other tabs, notifications and terminals. Set zoom to 100%. Use a 1440×900 or 1920×1080 window.

5. Optional: clean old test cases from **My Cases** so the recording starts tidy.

6. Do one dry run of the profile flow. Do not record the dry run; it creates a case.

> The app is a live AI system. A normal assessment takes a few seconds. If a provider is slow, keep talking — the backend has a bounded timeout and a Gemini fallback.

---

## 0:00–0:12 — Open on the landing page

**On screen:** <http://localhost:4173>

**Say:**

> “This is JanSahayak AI. It helps a citizen find the government schemes they qualify for, understand why, and know exactly what to do next. The problem is not a lack of schemes. It is that the rules are scattered, complex and hard to prove.”

**Do:** Scroll slowly once so the problem and solution cards are visible, then stop.

---

## 0:12–0:28 — Dashboard and scheme catalogue

**Do:** Click **Dashboard**. Pause for the scheme count. Then click **Scheme Discovery** and scroll one screen.

**Say:**

> “The app is backed by an indexed corpus of 19 schemes and 94 source-quoted rules. The dashboard shows the catalogue and previous cases. Every scheme is retrieved from the index, not hard-coded into the chat prompt.”

**Do:** Click **Citizen Profile**.

---

## 0:28–0:55 — Citizen profile

**Do:** Fill only the required fields, quickly:

1. Age: `40`
2. Gender: `Man`
3. Category: `OBC`
4. **Continue**
5. State: `Maharashtra`
6. **Rural**
7. **Continue**
8. Occupation: `Farmer`
9. Annual income: `Below Rs. 1 lakh (BPL)`
10. **Continue**

**Say:**

> “The citizen does not need to know scheme names. They answer a short household profile. The form asks only for eligibility-relevant information.”

**Do (step 4):**

11. In **Additional Context**, type: `I own 2 acres of cultivable land. I have Aadhaar, a bank account and land records.`
12. Tick **Land Ownership Records**.
13. Click **Run Eligibility Assessment**.

**Say:**

> “I’ll add the one fact that matters for the farmer schemes: two acres of cultivable land, with land records. Then the pipeline runs.”

---

## 0:55–1:20 — Eligibility results

**Wait for the results page (typically a few seconds).**

**Say:**

> “Here is the assessment. Two schemes are potentially eligible: MGNREGS and PM-KISAN. One needs more information, and two are not eligible with explicit reasons. Notice what the app does not do: it does not give a single opaque score. It separates what matched, what failed, and what is missing.”

**Do:** Point at the PM-KISAN card and the data-completeness bar.

**Say:**

> “The verdict comes from a deterministic Python engine. The LLM helps retrieve and explain, but it does not make the eligibility decision.”

---

## 1:20–1:38 — Evidence Explorer

**Do:** Click **Evidence Explorer**. Expand one criterion.

**Say:**

> “Every matched criterion expands to three things: what the citizen said, what the scheme requires, and a verbatim quotation from the source document — including the document name, page and section. That is the difference between an answer and an auditable answer.”

**Do:** Point at the quotation and the document metadata.

---

## 1:38–1:52 — Document readiness and application guide

**Do:** Click **Document Readiness**. Pause on the missing/available split. Then click **Application Guide** and scroll one guide.

**Say:**

> “The citizen sees which documents they already have and which are missing. The application guide gives ordered steps, the official portal, the helpline, and a clear warning that final eligibility and field verification are done by government officials.”

---

## 1:52–2:00 — Close

**Do:** Return to the results or stay on the guide.

**Say:**

> “The stack is tested: 165 tests passing, 29 out of 29 labelled verdicts correct, and every one of the 94 rules has a complete, verbatim source reference. JanSahayak does not replace the government office. It helps the citizen arrive prepared — with the right scheme, the right evidence and the right documents.”

**Stop recording.**

---

## Contingencies

| Situation | What to do |
|---|---|
| Results take longer than ~10 s | Keep narrating the pipeline stages; the request is bounded at 120 s |
| A provider error appears | Refresh once; the backend has Groq primary and Gemini fallback. If it persists, use the pre-recorded results screenshot and continue |
| The profile form resets | You are on the Vite dev server and a file changed. Use the production preview on port 4173 |
| Wrong schemes appear | Continue honestly: open Evidence Explorer and show why the engine reached that verdict. Do not claim a different result |
| A judge asks about scale | Say: “19 schemes today, demo corpus; expansion is roadmap, not a current claim” |

---

## Lines to avoid

Do **not** say or imply:

- that the project is government-approved, partnered or deployed;
- that it has real users, pilots or MoUs;
- national impact numbers or success rates;
- that it files applications automatically;
- that 29/29 means generalisation to all schemes.

The honest framing is stronger: a working prototype with auditable decisions, measured tests and a clear path to scale.
