# Submission package

**JanSahayak AI** — Homingo Hack Days Edition 01
Track: **Automation** · Problem: **B2 — AI for the Government Office**

| File | What it is |
|---|---|
| [`PITCH_DECK.md`](PITCH_DECK.md) | Six-slide pitch deck outline with speaker notes |
| [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md) | Timed two-minute recording script and contingency plan |
| [`PROJECT_DESCRIPTION.md`](PROJECT_DESCRIPTION.md) | Short, medium and form-ready descriptions for Homingo |
| [`AI_DISCLOSURE.md`](AI_DISCLOSURE.md) | Complete AI tools, APIs and libraries disclosure |
| [`diagrams/architecture.png`](diagrams/architecture.png) | Architecture diagram (PNG) |
| [`diagrams/architecture.svg`](diagrams/architecture.svg) | Editable architecture diagram |
| [`screenshots/`](screenshots/) | Real Playwright captures of the running app |
| [`tools/capture_screenshots.py`](tools/capture_screenshots.py) | Reproducible screenshot script |
| [`tools/make_architecture.py`](tools/make_architecture.py) | Reproducible diagram generator |

---

## Screenshots

All screenshots are captures of the running React app (production build) with the live FastAPI backend. No mock-ups.

### Landing page

![Landing page](screenshots/01-landing.png)

### Dashboard

![Dashboard](screenshots/02-dashboard.png)

### Scheme discovery

![Scheme discovery](screenshots/03-scheme-discovery.png)

### Citizen profile

![Citizen profile step 1](screenshots/04-profile-step1.png)

![Citizen profile step 4](screenshots/05-profile-step4.png)

### Eligibility results

![Eligibility results](screenshots/06-eligibility-results.png)

### Mobile results

![Mobile results](screenshots/06b-mobile-results.png)

### Evidence explorer

![Evidence explorer](screenshots/07-evidence-explorer.png)

### Document readiness

![Document readiness](screenshots/08-document-readiness.png)

### Application guide

![Application guide](screenshots/09-application-guide.png)

### My cases

![My cases](screenshots/10-my-cases.png)

---

## How the screenshots were produced

Prerequisites: backend on `:8000`, production preview on `:4173`.

```bash
# terminal 1
python run_backend.py

# terminal 2
cd frontend-react
npm run build
npm run preview -- --port 4173

# terminal 3
python submission/tools/capture_screenshots.py
```

The script drives the real profile wizard, runs a real assessment against the live backend, and captures each route. It uses `DEMO_BASE_URL` if set (default `http://localhost:4173`, the production preview).

The demo profile is synthetic: 40-year-old man, rural Maharashtra, OBC, small farmer, income below ₹1 lakh, Aadhaar, bank account, land records, 2 acres of cultivable land. The assessment returns **2 potentially eligible** schemes (MGNREGS, PM-KISAN).

---

## How the diagram was produced

```bash
python submission/tools/make_architecture.py
```

This writes `diagrams/architecture.svg`. The PNG is rendered from the SVG with Playwright at 2× scale. The diagram is hand-authored code, not an AI image generation.

---

## Evidence and honesty notes

- **Do not add** user counts, government partnerships, approvals, deployments or national impact statistics. None exist.
- 29/29 accuracy is a consistency result on a synthetic 29-case dataset authored against the same 19-scheme corpus. It is not a generalisation claim.
- The corpus is 19 central schemes, not national coverage.
- The product is an independent prototype and says so in the UI.
- Test results, provider checks and evaluation numbers come from commands run in this repository on 2026-12-07.

---

## Regenerating evidence

```bash
python -m pytest tests/ -v > evaluation/results/pytest_verbose.txt 2>&1
python evaluation/run_evaluation.py
python evaluation/check_providers.py --out evaluation/results/provider_check.json
```

Raw evidence lives in `evaluation/results/`.

---

## Legacy frontend

The Streamlit frontend (`frontend/`) has been removed. `frontend-react/` is the only supported UI. Any documentation that still mentions Streamlit is historical (the QA report records a legacy XSS fix from before removal).
