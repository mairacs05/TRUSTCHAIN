import hashlib
from pathlib import Path

import pytest

from core.pipeline import audit_file
from core.metadata import extract_metadata
from core.preferences import normalize_preferences

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def read_sample(filename):
    return (SAMPLES / filename).read_bytes()


def test_sha256_accuracy():
    data = read_sample("sample.txt")
    result = audit_file("sample.txt", data)

    assert result["sha256"] == hashlib.sha256(data).hexdigest()


def test_integrity_match():
    data = read_sample("sample.pdf")
    reference = hashlib.sha256(data).hexdigest()

    result = audit_file("sample.pdf", data, reference)

    assert result["integrity_result"]["status"] == "match"


def test_integrity_mismatch():
    data = read_sample("sample.pdf")

    result = audit_file("sample.pdf", data, "0" * 64)

    assert result["integrity_result"]["status"] == "mismatch"


def test_invalid_reference():
    result = audit_file(
        "sample.pdf",
        read_sample("sample.pdf"),
        "invalid-hash"
    )

    assert result["integrity_result"]["status"] == "invalid_reference"


def test_missing_reference():
    result = audit_file(
        "sample.pdf",
        read_sample("sample.pdf")
    )

    assert result["integrity_result"]["status"] == "not_assessed"


@pytest.mark.parametrize(
    "filename",
    ["sample.pdf", "sample.docx", "sample.txt"]
)
def test_text_extraction(filename):
    result = extract_metadata(
        filename,
        read_sample(filename)
    )

    assert result["metadata"]
    assert result["extracted_text"].strip()


@pytest.mark.parametrize(
    "filename",
    ["sample.png", "sample.jpg"]
)
def test_image_metadata(filename):
    result = extract_metadata(
        filename,
        read_sample(filename)
    )

    assert result["metadata"]["width"] > 0
    assert result["metadata"]["height"] > 0


def test_private_text_not_exposed():
    result = audit_file(
        "sample.txt",
        read_sample("sample.txt")
    )

    assert "extracted_text" not in result


def test_unsupported_file():
    result = audit_file("sample.xyz", b"test content")

    assert result["scan_status"] == "rejected"


def test_empty_file():
    result = audit_file("empty.txt", b"")

    assert result["scan_status"] == "rejected"


def test_standard_sensitivity():
    result = audit_file(
        "ai-generated-test.png",
        read_sample("ai-generated-test.png"),
        preferences={"sensitivity": "standard"}
    )

    rules = {flag["rule_id"] for flag in result["rule_flags"]}

    assert rules == {"SA-001", "SA-002", "SA-003"}


def test_low_sensitivity():
    result = audit_file(
        "ai-generated-test.png",
        read_sample("ai-generated-test.png"),
        preferences={"sensitivity": "low"}
    )

    rules = {flag["rule_id"] for flag in result["rule_flags"]}

    assert rules == {"SA-003"}


def test_custom_sensitivity():
    result = audit_file(
        "ai-generated-test.png",
        read_sample("ai-generated-test.png"),
        preferences={
            "sensitivity": "custom",
            "rules": ["SA-002"]
        }
    )

    rules = {flag["rule_id"] for flag in result["rule_flags"]}

    assert rules == {"SA-002"}


def test_format_restriction():
    result = audit_file(
        "sample.png",
        read_sample("sample.png"),
        preferences={"formats": [".pdf"]}
    )

    assert result["scan_status"] == "rejected"


def test_invalid_preferences():
    with pytest.raises(ValueError):
        normalize_preferences({
            "sensitivity": "invalid"
        })


def test_partial_evidence_verdict():
    result = audit_file(
        "sample.pdf",
        read_sample("sample.pdf")
    )

    assert result["scan_status"] == "partial"
    assert result["score"] is None
    assert result["verdict"] == "Insufficient evidence"