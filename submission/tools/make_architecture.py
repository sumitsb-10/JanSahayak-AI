"""Generate the architecture diagram (SVG) for the submission package."""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "submission" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1600, 1080
NAVY = "#0f2744"
TEAL = "#0d9488"
SLATE = "#475569"
LIGHT = "#f8fafc"
BORDER = "#cbd5e1"
AMBER = "#b45309"

parts: list[str] = []


def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def text(x, y, s, size=16, weight="400", fill=NAVY, anchor="start"):
    parts.append(
        f'<text x="{x}" y="{y}" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
        f'text-anchor="{anchor}">{esc(s)}</text>'
    )


def box(x, y, w, h, title, subtitle="", fill="#ffffff", stroke=BORDER, title_fill=NAVY, accent=None):
    parts.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    )
    if accent:
        parts.append(
            f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{accent}"/>'
        )
    lines = title.split("\n")
    start_y = y + (h / 2) - (len(lines) - 1) * 11 - (10 if subtitle else 0)
    for i, line in enumerate(lines):
        text(x + 16, start_y + i * 22, line, size=16, weight="600", fill=title_fill)
    if subtitle:
        sub_lines = subtitle.split("\n")
        for i, line in enumerate(sub_lines):
            text(
                x + 16,
                start_y + len(lines) * 22 + 4 + i * 16,
                line,
                size=12.5,
                fill=SLATE,
            )


def arrow(x1, y1, x2, y2, dashed=False, color=SLATE, label=None, lx=None, ly=None):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    parts.append(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="1.6"{dash} marker-end="url(#arrow)"/>'
    )
    if label:
        text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 6,
             label, size=11.5, fill=SLATE, anchor="middle")


parts.append(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
    f'viewBox="0 0 {W} {H}">'
)
parts.append(
    '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
    'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{SLATE}"/></marker></defs>'
)
parts.append(f'<rect width="{W}" height="{H}" fill="{LIGHT}"/>')

# Header
text(40, 52, "JanSahayak AI — implemented system architecture", size=27, weight="700")
text(
    40, 80,
    "Automation track · Problem B2: AI for the Government Office · citizen-facing welfare-scheme intelligence",
    size=14.5, fill=SLATE,
)

# Layer labels
for y, label in [
    (128, "CLIENTS"),
    (272, "API"),
    (432, "PIPELINE"),
    (606, "DECISION"),
    (780, "DATA"),
    (950, "TESTS"),
]:
    text(28, y, label, size=11.5, weight="700", fill=TEAL)

# Clients
box(150, 110, 170, 84, "Citizen", "browser / mobile web", accent=NAVY)
box(350, 110, 470, 84, "React SPA (8 workflow pages)",
    "Profile · Discovery · Results · Evidence · Documents · Guides · Cases · Dashboard", accent=TEAL)
box(850, 110, 270, 84, "Admin tooling", "ingestion / evaluation / provider checks")
box(1150, 110, 250, 84, "REST clients", "curl / OpenAPI at /docs")

arrow(320, 152, 350, 152)

# API
box(150, 240, 1250, 96, "FastAPI backend  (backend/main.py)",
    "POST /query · GET /schemes · GET /schemes/{id} · GET/POST/DELETE /cases · POST /documents/upload · POST /ingest · GET /health\n"
    "CORS allow-list · per-IP rate limiting (429 + Retry-After) · admin-key gate · upload type/size/path checks · bounded 120 s pipeline timeout",
    accent=TEAL)
arrow(585, 194, 585, 240, label="HTTPS / JSON", lx=655, ly=222)

# Pipeline band
parts.append(
    '<rect x="120" y="400" width="1310" height="150" rx="14" fill="#eef6f6" '
    f'stroke="#b7ddda" stroke-width="1.5"/>'
)
text(138, 424, "LangGraph 7-stage pipeline  (agents/pipeline.py)", size=15, weight="700", fill=NAVY)
text(138, 442, "Each stage is a typed node; state is passed through a directed acyclic graph.", size=12, fill=SLATE)

stages = [
    ("1", "validate\nprofile"),
    ("2", "retrieve\nschemes"),
    ("3", "evaluate\nrules"),
    ("4", "verify\nevidence"),
    ("5", "prepare\napplications"),
    ("6", "route human\nreview"),
    ("7", "generate\nreport"),
]
sx, sy, sw, sh, gap = 138, 460, 170, 74, 14
for i, (num, name) in enumerate(stages):
    x = sx + i * (sw + gap)
    parts.append(
        f'<rect x="{x}" y="{sy}" width="{sw}" height="{sh}" rx="9" fill="#ffffff" '
        f'stroke="#99c9c5" stroke-width="1.5"/>'
    )
    parts.append(f'<circle cx="{x + 20}" cy="{sy + 20}" r="11" fill="{TEAL}"/>')
    text(x + 20, sy + 24, num, size=12, weight="700", fill="#ffffff", anchor="middle")
    for j, line in enumerate(name.split("\n")):
        text(x + 38, sy + 26 + j * 17, line, size=13.5, weight="600", fill=NAVY)
    if i < len(stages) - 1:
        arrow(x + sw, sy + sh / 2, x + sw + gap - 2, sy + sh / 2)

arrow(710, 336, 710, 400, label="run_pipeline(description, profile)", lx=830, ly=372)

# Decision & grounding
box(120, 580, 385, 96, "Deterministic eligibility engine",
    "Python rules; the LLM never makes the decision.\n4 statuses incl. needs-info and human-review.",
    accent=AMBER)
box(525, 580, 385, 96, "Rule extractor + evidence verifier",
    "Every rule carries document, page, section and a\nverbatim quotation; references are re-checked.",
    accent=TEAL)
box(930, 580, 385, 96, "Scheme catalog + guide builder",
    "Grounded documents, steps, official URLs,\nhelplines; unverified LLM URLs are discarded.",
    accent=TEAL)

arrow(240, 550, 240, 580)
arrow(700, 550, 700, 580)
arrow(1120, 550, 1120, 580)

# Knowledge & providers
box(120, 740, 310, 96, "ChromaDB vector index",
    "66 indexed chunks · 19 schemes\nTop-k retrieval (k = 5)", accent=TEAL)
box(450, 740, 300, 96, "Scheme corpus",
    "data/sample_schemes.py + data/scheme_docs/\nPDF / DOCX ingestion, chunked", accent=TEAL)
box(770, 740, 250, 96, "SQLite case store",
    "data/cases.db — saved assessments\noptional, user-initiated", accent=TEAL)
box(1040, 740, 360, 96, "LLM & embedding providers",
    "Groq openai/gpt-oss-20b (primary, ~2 s)\nGemini 3.5 Flash (automatic fallback)\nGemini embeddings (3072-dim)", accent=NAVY)

arrow(275, 676, 275, 740, label="index / retrieve", lx=350, ly=710)
arrow(600, 676, 600, 740, label="catalog data", lx=655, ly=710)
arrow(900, 676, 900, 740, label="save case", lx=950, ly=710)
arrow(1220, 676, 1220, 740, dashed=True, label="LLM calls", lx=1280, ly=710)

# Provider-to-pipeline note
arrow(1390, 740, 1390, 496, dashed=True)
text(1404, 700, "retrieval expansion ·", size=11, fill=SLATE)
text(1404, 715, "rule extraction ·", size=11, fill=SLATE)
text(1404, 730, "guides · explainer", size=11, fill=SLATE)

# Quality gates
box(120, 900, 620, 86, "Automated test suite",
    "Python 3.13 · pytest · 165 passed, 25 skipped (intentional parametrization skips)\nCovers rules, evidence, security, rate limits, provider fallback", accent=TEAL)
box(770, 900, 320, 86, "Evaluation harness",
    "29 labelled scenarios · 29/29 expected statuses\n94/94 rules carry complete, verbatim provenance", accent=TEAL)
box(1120, 900, 280, 86, "UI evidence",
    "Playwright screenshots of the running app\n(11 real states captured)", accent=NAVY)

text(40, 1035,
     "All values shown are measured in this repository on 2026-12-07. The corpus is a 19-scheme demo corpus, not a national dataset.",
     size=12, fill=SLATE)
text(40, 1058,
     "JanSahayak AI is an independent civic-tech prototype. It is not affiliated with, endorsed by, or approved by any government body.",
     size=12, fill=SLATE)

parts.append("</svg>")
(OUT / "architecture.svg").write_text("\n".join(parts), encoding="utf-8")
print(OUT / "architecture.svg")
