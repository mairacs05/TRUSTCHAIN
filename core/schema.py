from uuid import uuid4
from datetime import datetime, timezone


SCHEMA_VERSION = "1.1"


def create_audit_result(filename: str) -> dict:

    return {
        "schema_version": SCHEMA_VERSION,
        "file_id": str(uuid4()),
        "filename": filename,
        "scan_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "sha256": None,
        "size_bytes": None,
        "extension": None,
        "scan_status": "pending",

        "metadata": {},

        "c2pa_result": {
            "status": "not_assessed",
            "claims": [],
            "reason": None
        },

        "ai_result": {
            "status": "not_assessed",
            "model_id": None,
            "model_version": None,
            "ai_likelihood": None,
            "reason": None
        },

        "integrity_result": {
            "status": "not_assessed",
            "reference_available": False
        },

        "policy_version": None,
        "rule_status": "not_assessed",
        "rule_flags": [],

        "evidence_coverage": {
            "available": [],
            "missing": [],
            "ratio": None
        },

        "ai_origin": "not_assessed",
        "score_breakdown": [],
        "duration_ms": None,

        "score": None,
        "verdict": "Insufficient evidence",
        "explanations": [],
        "recommendations": [],
        "warnings": []
    }
