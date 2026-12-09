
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
