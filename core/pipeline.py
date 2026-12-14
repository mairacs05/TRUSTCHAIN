from core.schema import create_audit_result
from core.validation import validate_file
from core.metadata import extract_metadata
from core.shadow_ai import analyze_shadow_ai
from core.hashing import verify_integrity
from core.preferences import (
    normalize_preferences,
    is_format_selected,
    build_scan_policy
)


def audit_file(filename, data, expected_hash=None, preferences=None):

    result = create_audit_result(filename)

    preferences = normalize_preferences(preferences)
    result["scan_preferences"] = preferences

    validation = validate_file(filename, data)

    result["size_bytes"] = validation["size_bytes"]
    result["extension"] = validation["extension"]

    result["integrity_result"] = {
        "status": "not_assessed",
        "reference_available": False
    }

    if not validation["valid"]:
        result["scan_status"] = "rejected"
        result["verdict"] = "File rejected"
        result["warnings"].append(validation["message"])
        return result

    if not is_format_selected(filename, preferences):
        result["scan_status"] = "rejected"
        result["verdict"] = "File excluded"
        result["warnings"].append(
            "File format excluded by scan preferences."
        )
        return result

    extracted = extract_metadata(filename, data)

    result["sha256"] = extracted["sha256"]
    result["metadata"] = extracted["metadata"]
    result["warnings"].extend(extracted["warnings"])

    result["evidence_coverage"]["available"].append(
        "sha256"
    )

    if expected_hash:
        result["integrity_result"]["reference_available"] = True

        valid_reference = (
            isinstance(expected_hash, str)
            and len(expected_hash.strip()) == 64
            and all(
                c in "0123456789abcdefABCDEF"
                for c in expected_hash.strip()
            )
        )

        if not valid_reference:
            result["integrity_result"]["status"] = (
                "invalid_reference"
            )
            result["warnings"].append(
                "Invalid SHA-256 reference hash."
            )

        elif verify_integrity(data, expected_hash):
            result["integrity_result"]["status"] = "match"

        else:
            result["integrity_result"]["status"] = "mismatch"
            result["warnings"].append(
                "File differs from the supplied reference."
            )

    result["metadata_status"] = extracted["status"]

    if extracted["status"] != "success":
        result["warnings"].append(
            "Metadata or text extraction incomplete. "
            "Available evidence will still be assessed."
        )

    if result["metadata"]:
        result["evidence_coverage"]["available"].append(
            "metadata"
        )

    shadow = analyze_shadow_ai(
        filename,
        extracted["metadata"],
        policy=build_scan_policy(preferences)
    )

    result["rule_status"] = shadow["status"]
    result["rule_flags"] = shadow["flags"]
    result["policy_version"] = shadow["policy_version"]

    result["warnings"].extend(shadow["warnings"])

    if shadow["status"] == "success":
        result["evidence_coverage"]["available"].append(
            "policy_assessment"
        )

    for flag in shadow["flags"]:
        result["explanations"].append(flag["reason"])

    if shadow["flags"]:
        result["recommendations"].append(
            "Review the matched indicators against "
            "the organization's approved AI usage policy."
        )

    if result["integrity_result"]["status"] == "mismatch":
        result["recommendations"].append(
            "Investigate the reference hash mismatch."
        )

    result["evidence_coverage"]["missing"] = [
        "c2pa_assessment",
        "ai_detection",
        "trust_scoring"
    ]

    if not result["metadata"] or extracted["status"] != "success":
        result["evidence_coverage"]["missing"].append(
            "metadata"
        )

    if shadow["status"] != "success":
        result["evidence_coverage"]["missing"].append(
            "policy_assessment"
        )

    result["scan_status"] = "partial"

    result["recommendations"].append(
        "Complete remaining provenance and AI assessments "
        "before assigning a final trust verdict."
    )

    return result