"""
backend/main.py
FastAPI application exposing the multi-agent pipeline as REST endpoints.

Endpoints:
  GET  /health          — liveness check + ChromaDB document count
  POST /query           — run the full 4-agent pipeline for a citizen query
  GET  /schemes         — list all indexed schemes (titles + IDs)
  POST /ingest          — trigger re-ingestion of scheme documents
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Force UTF-8 output so Unicode characters in prompts/logs don't crash on Windows cp1252
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

import logging
import re
import threading
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Header,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
import config

from backend.models import (
    QueryRequest,
    NavigatorResponse,
    ApplicationGuideResponse,
    EligibilityResultResponse,
    CriterionEvidenceResponse,
    HealthResponse,
    CaseCreateRequest,
    CaseSummaryResponse,
    CaseDetailResponse,
)
from backend.scheme_catalog import get_scheme_catalog, get_scheme_by_id
from backend import case_store
from backend.rate_limit import enforce_rate_limit
from agents.pipeline import run_pipeline
from agents.vector_store import get_vectorstore

logger = logging.getLogger("jansahayak.api")


app = FastAPI(
    title="JanSahayak AI — Government Benefits Intelligence Platform",
    description="A multi-agent AI system that helps citizens discover eligible government schemes.",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "x-admin-key"],
)


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check():
    """Liveness + readiness check."""
    try:
        vs = get_vectorstore()
        count = vs._collection.count()
    except Exception:
        count = None
    return HealthResponse(status="ok", version="1.1.0", indexed_schemes=count)


# ─── Query Pipeline ───────────────────────────────────────────────────────────

@app.post("/query", response_model=NavigatorResponse, tags=["Navigator"])
def query_schemes(
    request: QueryRequest,
    _: None = Depends(enforce_rate_limit),
):
    """
    Run the full 7-stage pipeline:
    Profile Validation -> Retrieval -> Deterministic Rule Evaluation ->
    Evidence Verification -> Application Readiness -> Human Review Routing -> Report
    """
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(run_pipeline, request.description, request.profile)
    try:
        result = future.result(timeout=config.PIPELINE_TIMEOUT_SECONDS)
    except FuturesTimeoutError:
        future.cancel()
        raise HTTPException(
            status_code=504,
            detail="Pipeline processing timed out. Please try again with a shorter description.",
        )
    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Pipeline processing failed (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=500,
            detail="Pipeline processing failed. Please verify backend configuration and try again.",
        )
    finally:
        executor.shutdown(wait=False)

    response = NavigatorResponse(
        plain_summary=result.plain_summary,
        eligible_scheme_count=result.eligible_scheme_count,
        scheme_titles=result.scheme_titles,
        requires_human_review=result.requires_human_review,
        application_guides=[
            ApplicationGuideResponse(
                scheme_id=g.scheme_id,
                scheme_title=g.scheme_title,
                ministry=g.ministry,
                required_documents=g.required_documents,
                missing_documents=g.missing_documents,
                missing_information=g.missing_information,
                application_steps=g.application_steps,
                apply_url=g.apply_url,
                verified_url=g.verified_url,
                helpline=g.helpline,
                verified_helpline=g.verified_helpline,
                estimated_time=g.estimated_time,
                tips=g.tips,
                human_verification_warnings=g.human_verification_warnings,
                matched_criteria=g.matched_criteria,
                notes=g.notes,
            )
            for g in result.application_guides
        ],
        eligibility_results=[
            EligibilityResultResponse(
                scheme_id=r.scheme_id,
                scheme_title=r.scheme_title,
                ministry=r.ministry,
                status=r.status,
                eligible=r.eligible,
                confidence=r.confidence,
                matched_criteria=r.matched_criteria,
                disqualifiers=r.disqualifiers,
                notes=r.notes,
                needs_more_info=r.needs_more_info,
                requires_human_review=r.requires_human_review,
                missing_information=r.missing_information,
                data_completeness=r.data_completeness,
                official_url=r.official_url,
                document_name=r.document_name,
                criteria_evidence=[
                    CriterionEvidenceResponse(
                        criterion_id=ev.criterion_id,
                        citizen_info=ev.citizen_info,
                        scheme_requirement=ev.scheme_requirement,
                        status=ev.status,
                        source_quotation=ev.source_quotation,
                        document_name=ev.document_name,
                        page_number=ev.page_number,
                        section_heading=ev.section_heading,
                    )
                    for ev in r.criteria_evidence
                ],
            )
            for r in result.eligibility_results
        ],
    )

    if request.save_case:
        profile_dict = request.profile.model_dump() if request.profile else None
        default_title = (
            request.case_title
            or (profile_dict.get("full_name") if profile_dict else None)
            or f"Assessment ({result.eligible_scheme_count} eligible)"
        )
        saved = case_store.create_case(
            title=default_title,
            status="completed" if result.eligible_scheme_count > 0 else "needs_review",
            description=request.description,
            citizen_profile=profile_dict,
            result=response.model_dump(),
        )
        response.case_id = saved["id"]

    return response


# ─── List Schemes ─────────────────────────────────────────────────────────────

@app.get("/schemes", tags=["Navigator"])
def list_schemes():
    """Return all indexed schemes enriched with structured catalog metadata."""
    try:
        catalog = get_scheme_catalog()
        catalog_by_id = {s["id"]: s for s in catalog}
        seen = {}
        try:
            vs = get_vectorstore()
            collection = vs._collection.get(include=["metadatas"])
            for meta in collection.get("metadatas", []):
                sid = meta.get("id", meta.get("source", "unknown"))
                if sid not in seen:
                    if sid in catalog_by_id:
                        seen[sid] = catalog_by_id[sid]
                    else:
                        seen[sid] = {
                            "id": sid,
                            "title": meta.get("title", "Unknown"),
                            "ministry": meta.get("ministry", ""),
                            "tags": meta.get("tags", ""),
                            "category": "Social Welfare",
                            "jurisdiction": "Central",
                            "official_url": "",
                            "helpline": "",
                            "overview": "",
                            "eligibility_criteria": [],
                            "required_documents": [],
                            "application_steps": [],
                            "content": "",
                        }
        except Exception:
            pass
        if not seen:
            for item in catalog:
                seen[item["id"]] = item
        return {"count": len(seen), "schemes": list(seen.values())}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Scheme catalog load failed (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=500,
            detail="Unable to load the scheme catalog. Please try again later.",
        )


@app.get("/schemes/{scheme_id}", tags=["Navigator"])
def get_scheme_detail(scheme_id: str):
    """Return full details for a single scheme."""
    scheme = get_scheme_by_id(scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")
    return scheme


# ─── Cases Persistence ────────────────────────────────────────────────────────

@app.get("/cases", response_model=list[CaseSummaryResponse], tags=["Cases"])
def list_saved_cases():
    """List all saved citizen assessment cases."""
    return case_store.list_cases()


@app.post("/cases", response_model=CaseDetailResponse, tags=["Cases"])
def save_case(
    payload: CaseCreateRequest,
    _: None = Depends(enforce_rate_limit),
):
    """Save an assessment case."""
    return case_store.create_case(
        title=payload.title,
        status=payload.status,
        description=payload.description,
        citizen_profile=payload.citizen_profile,
        result=payload.result,
    )


@app.get("/cases/{case_id}", response_model=CaseDetailResponse, tags=["Cases"])
def get_saved_case(case_id: str):
    """Retrieve a saved assessment case by ID."""
    record = case_store.get_case(case_id)
    if not record:
        raise HTTPException(status_code=404, detail="Case not found")
    return record


@app.delete("/cases/{case_id}", tags=["Cases"])
def delete_saved_case(case_id: str):
    """Delete a saved assessment case."""
    deleted = case_store.delete_case(case_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Case not found")
    return {"deleted": True, "id": case_id}


# ─── Re-ingest & Document Upload ──────────────────────────────────────────────

_INGEST_LOCK = threading.Lock()


def _verify_admin_key(x_admin_key: str | None):
    if not config.ADMIN_API_KEY:
        raise HTTPException(
            status_code=503,
            detail=(
                "Admin endpoints are disabled. Set ADMIN_API_KEY in the backend "
                "environment and send it in the x-admin-key header."
            ),
        )
    if x_admin_key != config.ADMIN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing admin API key.")


def _run_ingest():
    with _INGEST_LOCK:
        from ingestion.ingest import ingest
        ingest()


@app.post("/documents/upload", tags=["System"])
async def upload_scheme_document(
    file: UploadFile = File(...),
    x_admin_key: str | None = Header(default=None),
    _: None = Depends(enforce_rate_limit),
):
    """Upload a validated PDF, DOCX, or TXT scheme document (size-limited)."""
    _verify_admin_key(x_admin_key)

    raw_name = os.path.basename(file.filename or "")
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", raw_name)
    if not safe_name or safe_name in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid uploaded filename.")
    ext = os.path.splitext(safe_name)[1].lower()
    if ext not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Only .pdf, .docx, and .txt files are allowed.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    if ext == ".pdf" and not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Invalid PDF file signature.")
    if ext == ".docx" and not content.startswith(b"PK"):
        raise HTTPException(status_code=400, detail="Invalid DOCX file signature.")

    os.makedirs(config.SCHEME_DOCS_DIR, exist_ok=True)
    docs_root = os.path.realpath(config.SCHEME_DOCS_DIR)
    dest_path = os.path.realpath(os.path.join(docs_root, safe_name))
    if os.path.dirname(dest_path) != docs_root:
        raise HTTPException(status_code=400, detail="Invalid upload destination.")
    with open(dest_path, "wb") as f:
        f.write(content)

    return {"uploaded": True, "filename": safe_name, "bytes": len(content)}


@app.post("/ingest", tags=["System"])
def trigger_ingest(
    background_tasks: BackgroundTasks,
    x_admin_key: str | None = Header(default=None),
    _: None = Depends(enforce_rate_limit),
):
    """
    Trigger re-ingestion of scheme documents in the background.
    Useful after adding new PDFs to data/scheme_docs/.
    """
    _verify_admin_key(x_admin_key)
    background_tasks.add_task(_run_ingest)
    return {"message": "Ingestion started in background. Check server logs for progress."}


# ─── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
