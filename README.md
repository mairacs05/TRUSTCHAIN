# TRUSTCHAIN

### Evidence-Driven File Security Auditing

TRUSTCHAIN is a local-first file security auditing application developed as an Information Security academic project at the University of Sargodha.

The system combines file validation, cryptographic hashing, metadata extraction, configurable AI usage policies, and structured evidence reporting through an interactive web interface.

## Implemented Features

- Secure file validation and ingestion
- SHA-256 cryptographic fingerprinting
- Reference hash integrity verification
- PDF, DOCX, TXT, PNG, JPG and JPEG support
- PDF text extraction without a fixed page limit
- Document and image metadata extraction
- Shadow-AI policy indicator assessment
- Configurable standard, low and custom sensitivity
- Single-file and multiple-file auditing
- ZIP archive and folder auditing
- SHA-256-based duplicate detection
- Structured security evidence and recommendations
- JSON audit report export
- Session-based scan preferences
- Responsive Crimson Protocol interface
- Human-readable metadata and evidence presentation

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python 3.11, FastAPI |
| API Server | Uvicorn |
| Frontend | React, Vite |
| Animations | Framer Motion |
| Icons | Lucide React |
| Cryptographic Hashing | hashlib, SHA-256 |
| Image Processing | Pillow |
| PDF Processing | pypdf |
| DOCX Processing | python-docx |
| Testing | pytest |

## System Architecture

React Frontend
    |
    | REST API
    v
FastAPI Backend
    |
    v
File Validation and Secure Ingestion
    |
    v
SHA-256 and Metadata Extraction
    |
    v
Shadow-AI Policy Assessment
    |
    v
Structured Evidence and Audit Results

## Supported Upload Modes

| Upload Mode | Configured Limit |
|---|---|
| Single file | 100 MiB |
| Multiple files | 500 MiB combined |
| Folder | 500 MiB combined |
| ZIP archive | 250 MiB compressed |
| Extracted archive | 500 MiB |
| Batch file count | 200 files |

Additional validation restrictions apply to individual formats.

## Installation

Clone the repository:

    git clone https://github.com/mairacs05/TRUSTCHAIN.git
    cd TRUSTCHAIN
    git checkout maira-dev

Create a Python virtual environment:

    python -m venv .venv

Install backend dependencies on Windows:

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Start the backend:

    .\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000

In a separate terminal, install and start the frontend:

    cd frontend
    npm install
    npm run dev

Open the application:

    http://localhost:5173/

API documentation:

    http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Backend health check |
| POST | /api/audit | Single-file audit |
| POST | /api/audit/batch | Multiple-file audit |
| POST | /api/audit/zip | ZIP archive audit |

## Security and Privacy

- File content is processed locally in the current configuration.
- Original file contents are not intentionally persisted by the audit pipeline.
- Extracted document text is not exposed in audit JSON responses.
- Browser session storage retains scan preferences rather than uploaded files or audit results.
- Embedded metadata is treated as evidence, not proof of authenticity.
- Policy indicators do not independently establish AI-generated content.
- Missing evidence is explicitly reported.
- Integrity verification requires a trusted reference hash.
- Incomplete assessments do not receive fabricated trust scores.

## Testing and Verification

The current automated test suite contains 33 passing tests:

| Category | Passed |
|---|---|
| Core security and preferences | 19 |
| Secure ingestion | 6 |
| Shadow-AI policy assessment | 8 |
| Total | 33 |

Run the test suite:

    .\.venv\Scripts\python.exe -m pytest tests -v

Additional manual and API verification includes:

- Single-file, batch and ZIP audit requests
- Scan preference enforcement
- Invalid configuration handling
- Browser session preference persistence
- Single-file JSON export
- Duplicate file detection
- Successful extraction from a 120-page PDF
- Frontend production build

## Current Limitations

- C2PA verification, AI detection, final trust scoring and PDF report generation are pending integration.
- OCR is not currently implemented for scanned documents.
- DOCX extraction covers main paragraphs and table content, not every embedded document element.
- Maximum-size performance and cloud hosting limits require further testing.
- Batch JSON export requires final browser verification.
- Metadata and policy indicators cannot independently establish authenticity.

## Project Status

The individual security engine, ingestion pipeline, scan configuration and frontend implementation are available on the maira-dev branch.

The complete project requires integration and final verification of the remaining group modules.

## Contributors

- Maira Tehreem
- Noor Fatima

Department of Computer Science
University of Sargodha

Information Security - Academic Project, 2026
