"""TRUSTCHAIN web API. Run with: python -m uvicorn api:app --port 8000"""
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Thread
import json
import os

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, Response
from starlette.concurrency import run_in_threadpool

from core.ai_image_detector import MODELS
from core.ai_models import get_session
from core.ai_text_detector import MODEL_FILE, get_tokenizer
from core.batch import audit_batch
from core.ingestion import ingest_zip
from core.pdf_report import generate_pdf_report
from core.pipeline import audit_file
from core.preferences import normalize_preferences
from core.store import results

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "frontend" / "dist"

MEGABYTE = 1024 * 1024
MAX_FILE_SIZE = 100 * MEGABYTE
MAX_BATCH_FILES = 200
MAX_BATCH_SIZE = 500 * MEGABYTE
MAX_ZIP_SIZE = 250 * MEGABYTE
MAX_REPORT_FILES = 200

# Online, Vercel gives the addresses of this website in these variables.
ONLINE_HOSTS = [os.environ[name] for name in (
    "VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL",
) if os.environ.get(name)]


def load_models():
    """Load the AI models early, so the first scan is not slow."""
    for path in [*(model[0] for model in MODELS.values()), MODEL_FILE]:
        get_session(path)
    get_tokenizer()


@asynccontextmanager
async def lifespan(_):
    Thread(target=load_models, daemon=True).start()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="TRUSTCHAIN Security API",
    description="Local file integrity, provenance and AI-content audit",
    version="2.0.0")

# Other websites open in the same browser must not reach this local API.
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "testserver", *ONLINE_HOSTS])
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"])


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def parse_preferences(raw):
    try:
        return normalize_preferences(json.loads(raw) if raw else None)
    except (ValueError, TypeError):
        raise HTTPException(400, "Invalid scan preferences.")


def clean_name(filename):
    name = (filename or "unknown").replace("\\", "/").rsplit("/", 1)[-1]
    return "".join(c for c in name if c.isprintable())[:200] or "unknown"


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "version": app.version}


@app.get("/api/evaluation")
def evaluation():
    """Measured accuracy of the AI models on our hold-out files."""
    path = ROOT / "evaluation" / "results.json"
    if not path.exists():
        raise HTTPException(404, "The models have not been evaluated yet.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/audit")
async def single_audit(
    file: UploadFile = File(...),
    expected_hash: str | None = Form(None),
    preferences: str | None = Form(None),
):
    settings = parse_preferences(preferences)
    data = await file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(413, "File exceeds 100 MB limit.")

    reference = (expected_hash or "").strip().lower() or None
    result = await run_in_threadpool(
        audit_file, clean_name(file.filename), data, reference, settings)
    results.add(result)
    return result


@app.post("/api/audit/batch")
async def batch_audit(
    files: list[UploadFile] = File(...),
    preferences: str | None = Form(None),
):
    settings = parse_preferences(preferences)
    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(413, "Maximum 200 files per batch.")

    accepted, rejected, total_size = [], [], 0
    for file in files:
        filename = clean_name(file.filename)
        data = await file.read(MAX_FILE_SIZE + 1)
        total_size += len(data)
        if total_size > MAX_BATCH_SIZE:
            raise HTTPException(413, "Batch exceeds 500 MB limit.")
        if len(data) > MAX_FILE_SIZE:
            rejected.append({
                "filename": filename,
                "reason": "File exceeds 100 MB limit."})
            continue
        accepted.append({"filename": filename, "data": data})

    batch = await run_in_threadpool(
        audit_batch, accepted, rejected, None, settings)
    for result in batch["results"]:
        results.add(result)
    return batch


@app.post("/api/audit/zip")
async def zip_audit(
    file: UploadFile = File(...),
    preferences: str | None = Form(None),
):
    settings = parse_preferences(preferences)
    if not (file.filename or "").lower().endswith(".zip"):
        raise HTTPException(400, "Please upload a ZIP archive.")
    data = await file.read(MAX_ZIP_SIZE + 1)
    if len(data) > MAX_ZIP_SIZE:
        raise HTTPException(413, "ZIP exceeds 250 MB limit.")

    ingestion = await run_in_threadpool(ingest_zip, data)
    batch = await run_in_threadpool(
        audit_batch, ingestion["accepted"], ingestion["rejected"],
        ingestion["warnings"], settings)
    batch["source"] = "zip"
    batch["ingestion_status"] = ingestion["status"]
    for result in batch["results"]:
        results.add(result)
    return batch


@app.get("/api/report.pdf")
async def pdf_report(
    id: list[str] = Query(..., max_length=MAX_REPORT_FILES),
):
    found = [results.get(file_id) for file_id in dict.fromkeys(id)]
    if None in found:
        raise HTTPException(
            404, "This result is no longer stored. Scan the file again.")
    content = await run_in_threadpool(generate_pdf_report, found)
    return Response(content, media_type="application/pdf", headers={
        "Content-Disposition":
            'attachment; filename="trustchain-report.pdf"'})


@app.get("/{path:path}", include_in_schema=False)
def website(path: str):
    """Serve the built website, so one command runs the whole project."""
    if path.startswith("api/"):
        raise HTTPException(404, "Not found.")
    target = (DIST / path).resolve()
    if path and target.is_relative_to(DIST) and target.is_file():
        return FileResponse(target)
    if (DIST / "index.html").exists():
        return FileResponse(DIST / "index.html")
    raise HTTPException(
        404, "Build the website first: npm --prefix frontend run build")
