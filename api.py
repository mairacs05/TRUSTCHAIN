
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from core.pipeline import audit_file

app = FastAPI(
    title="TRUSTCHAIN Security API",
    description="Digital Content Security and Evidence Analysis",
    version="1.0.0"
)

MAX_FILE_SIZE = 10 * 1024 * 1024

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


@app.get("/")
def root():
    return {
        "project": "TRUSTCHAIN",
        "version": "1.0.0",
        "status": "online"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "TRUSTCHAIN Security Engine",
        "version": "1.0.0"
    }


@app.post("/api/audit")
async def security_audit(
    file: UploadFile = File(...),
    expected_hash: str | None = Form(None)
):
    try:
        data = await file.read(MAX_FILE_SIZE + 1)

        if len(data) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File exceeds 10 MB limit."
            )

        filename = (file.filename or "unknown").replace(
            "\\", "/"
        ).rsplit("/", 1)[-1]

        reference = (
            expected_hash.strip().lower()
            if expected_hash else None
        )

        result = await run_in_threadpool(
            audit_file,
            filename,
            data,
            reference
        )

        return result

    finally:
        await file.close()

from core.batch import audit_batch
from core.ingestion import ingest_zip

MAX_BATCH_FILES = 50
MAX_BATCH_SIZE = 50 * 1024 * 1024
MAX_ZIP_SIZE = 20 * 1024 * 1024


@app.post("/api/audit/batch")
async def batch_security_audit(
    files: list[UploadFile] = File(...)
):
    accepted = []
    rejected = []
    total_size = 0

    try:
        if len(files) > MAX_BATCH_FILES:
            raise HTTPException(
                status_code=413,
                detail="Maximum 50 files per batch."
            )

        for file in files:

            filename = (file.filename or "unknown").replace(
                "\\", "/"
            ).rsplit("/", 1)[-1]

            data = await file.read(MAX_FILE_SIZE + 1)

            total_size += len(data)

            if total_size > MAX_BATCH_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="Batch exceeds 50 MB limit."
                )

            if len(data) > MAX_FILE_SIZE:
                rejected.append({
                    "filename": filename,
                    "reason": "File exceeds 10 MB limit."
                })
                continue

            accepted.append({
                "filename": filename,
                "data": data
            })

        return await run_in_threadpool(
            audit_batch,
            accepted,
            rejected
        )

    finally:
        for file in files:
            await file.close()


@app.post("/api/audit/zip")
async def zip_security_audit(
    file: UploadFile = File(...)
):
    try:
        data = await file.read(MAX_ZIP_SIZE + 1)

        if len(data) > MAX_ZIP_SIZE:
            raise HTTPException(
                status_code=413,
                detail="ZIP exceeds 20 MB limit."
            )

        if not (file.filename or "").lower().endswith(".zip"):
            raise HTTPException(
                status_code=400,
                detail="Please upload a ZIP archive."
            )

        ingestion = await run_in_threadpool(
            ingest_zip,
            data
        )

        result = await run_in_threadpool(
            audit_batch,
            ingestion["accepted"],
            ingestion["rejected"],
            ingestion["warnings"]
        )

        result["source"] = "zip"
        result["ingestion_status"] = ingestion["status"]

        return result

    finally:
        await file.close()

