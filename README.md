# TRUSTCHAIN

### AI Content Provenance & Shadow-AI Cloud Data Integrity Auditor

**Verify Origin. Assess Content. Explain Risk.**

## Live website

### 🔗 [trustchain-audit.vercel.app](https://trustchain-audit.vercel.app)

We deployed TRUSTCHAIN on Vercel, so you can try it in the browser without
installing anything. The first scan can take longer while the AI models load.

> **The live website is for small files only, up to 4.5 MB.**
> For bigger files, run TRUSTCHAIN on your own computer. See [Start](#start).

| | Live website | On your own computer |
|---|---|---|
| One file | Up to 4.5 MB | Up to 100 MB |
| ZIP archive | Up to 4.5 MB | Up to 250 MB |
| Where files are checked | On the server, not stored | On your computer, nothing is uploaded |

The checks and the scoring are the same in both. Use your own computer for
private files too.

## About

TRUSTCHAIN is a local-first security auditing platform designed to address digital content authenticity, file integrity, and the risks associated with undisclosed or unauthorized AI usage.

It combines cryptographic fingerprinting, C2PA provenance verification, metadata intelligence, AI content detection, and configurable Shadow-AI policy assessment to provide transparent, evidence-based trust evaluations.

Rather than declaring content authentic or fake based on a single indicator, TRUSTCHAIN combines available security evidence, explains its findings, and highlights potential risks while acknowledging uncertainty.

When you run it on your own computer, all file analysis is performed locally, prioritizing privacy, traceability, and explainability.

## Start

You need Windows, Python 3.12 or newer and Node.js 20.19 or newer.

Double-click `start.bat`. The first run installs the packages, downloads the AI
models (about 780 MB) and builds the website. After that it opens
<http://localhost:8000> directly.

After changing the website code, run `npm run build` in `frontend`.
The live website does not change by itself. It has to be deployed again.

## What it checks

| Check | How | What it can tell |
|---|---|---|
| File safety | Type, size and structure checks | Wrong, damaged or unsafe files are stopped |
| Digital signature | C2PA Content Credentials | Who signed the file, and if it changed later |
| Fingerprint | SHA-256 | If the file matches a trusted hash |
| AI content | Pretrained AI models | How likely it is that AI made the picture or text |
| AI tool traces | Six policy rules | AI tool names, settings or phrases left in the file |

Supported files: PNG, JPG, PDF, DOCX, PPTX and TXT, up to 100 MB each. You can also
scan many files, a folder or a ZIP (up to 250 MB and 200 files).

## The score

    score = 0.45 x origin + 0.30 x AI content + 0.25 x AI tool traces

- A check that could not run is left out, and the other weights are scaled up.
  It never counts as zero.
- If less than half of the total weight could be checked, there is no score.
- A broken signature or a different hash limits the score to 20.
- Without proof of origin the score cannot pass 70.

| Verdict | Meaning |
|---|---|
| Verified | 75 or more, with a trusted signature or a matching hash |
| Needs review | Nothing is broken, but something is missing or unclear |
| Suspicious | The file changed, or two checks point to hidden AI use |
| Insufficient evidence | Too few checks could run |

## AI models

We did not train the detection models. We use pretrained ones and trained only a
small logistic regression layer on top, which combines their answers.

| Model | Used for | Licence |
|---|---|---|
| CommunityForensics ViT | Pictures | MIT |
| SMOGY | Pictures | CC BY-NC 4.0 (non-commercial only) |
| SwinV2 AI image detector | Pictures | Apache 2.0 |
| Vanguard (ModernBERT) | English text | MIT |

The layer was trained on 180 pictures and 180 texts, and tested on others that
were not used in training:

| Test | Files | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Pictures | 120 | 94.2% | 93.4% | 95.0% | 94.2% |
| English text | 120 | 99.2% | 100% | 98.3% | 99.2% |

Full results: `evaluation/results.json`. To repeat the test:

    .venv\Scripts\python scripts\fetch_samples.py
    .venv\Scripts\python scripts\train_fusion.py
    .venv\Scripts\python scripts\evaluate_models.py

## Limits

- AI detection is an estimate, not proof.
- The test data comes from five picture generators (Defactify) and ChatGPT
  answers from 2023 (HC3). Newer AI tools may be harder to detect.
- The text model needs at least 60 words of English. Under 150 words it is less
  reliable. Stories, emails and text rewritten to sound human are often missed.
- Most files have no C2PA signature. That does not mean they are fake.
- A valid signature shows who signed the file, not that its content is true.
- Scanned PDFs are not read, because there is no OCR.

## Project structure

    api.py               Web server and API
    index.py, vercel.json  Settings for the live website
    core/                All checks, scoring and the PDF report
    config/              AI policy, trusted certificates and model weights
    frontend/            React website
    scripts/             Model download, training and evaluation
    tests/               Automated tests
    report/              Final project report (PDF and Word)

| Method | Address | Purpose |
|---|---|---|
| POST | `/api/audit` | Scan one file |
| POST | `/api/audit/batch` | Scan several files |
| POST | `/api/audit/zip` | Scan a ZIP |
| GET | `/api/report.pdf?id=...` | PDF report of finished scans |
| GET | `/api/evaluation` | Measured model accuracy |
| GET | `/api/health` | Server status |

## Tests

    .venv\Scripts\python -m pytest tests
    npm --prefix frontend test

The signed test files in `tests/fixtures` use a demo certificate made by
`scripts/make_c2pa_fixtures.py`. It is trusted only so that the app can be shown
working. Remove `config/trust/trustchain_demo_root.pem` for real use.

## Team

Maira Tehreem and Noor Fatima, Department of Computer Science, University of
Sargodha. Information Security project, 2026.

## License

Copyright (c) 2026 Maira Tehreem and Noor Fatima.

The original TRUSTCHAIN source code is licensed under the MIT License.
See [LICENSE](LICENSE) for the full license text.

Third-party libraries, pretrained AI models, datasets, and external assets
remain subject to their respective licenses.

The SMOGY model is licensed under CC BY-NC 4.0 and is restricted to
non-commercial use. The MIT License does not override these restrictions.

Users must retain the original copyright and license notices when
redistributing the software or substantial portions of its source code.
