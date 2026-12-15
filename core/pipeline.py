from time import perf_counter

from core.ai_image_detector import detect_ai_image
from core.ai_text_detector import detect_ai_text
from core.c2pa_verifier import verify_c2pa
from core.schema import create_audit_result
from core.trust_scoring import calculate_trust_score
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

    started = perf_counter()
    result = create_audit_result(filename)

    preferences = normalize_preferences(preferences)
    result["scan_preferences"] = preferences

    validation = validate_file(filename, data)

    result["size_bytes"] = validation["size_bytes"]
    result["extension"] = validation["extension"]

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

    result["c2pa_result"] = verify_c2pa(filename, data)

    if result["extension"] in {".png", ".jpg", ".jpeg"}:
        result["ai_result"] = detect_ai_image(data)
    else:
        result["ai_result"] = detect_ai_text(extracted["extracted_text"])

        if (
            result["extension"] == ".pptx"
            and result["ai_result"]["ai_likelihood"] is not None
        ):
            # The model was tested on paragraphs, not on bullet points.
            result["ai_result"]["reason"] += (
                " Short bullet points are harder to judge than paragraphs."
            )

    shadow = analyze_shadow_ai(
        filename,
        extracted["metadata"],
        policy=build_scan_policy(preferences),
        text=extracted["extracted_text"]
    )

    result["rule_status"] = shadow["status"]
    result["rule_flags"] = shadow["flags"]
    result["policy_version"] = shadow["policy_version"]

    result["warnings"].extend(shadow["warnings"])

    trust = calculate_trust_score(result)

    result["score"] = trust["score"]
    result["verdict"] = trust["verdict"]
    result["ai_origin"] = trust["ai_origin"]
    result["score_breakdown"] = trust["breakdown"]
    result["evidence_coverage"] = trust["coverage"]
    result["explanations"] = trust["reasons"] + [
        flag["reason"] for flag in shadow["flags"]
    ]
    result["recommendations"] = trust["actions"]

    # "partial" means at least one check could not run on this file.
    failed = (
        extracted["status"] != "success"
        or shadow["status"] != "success"
        or result["c2pa_result"]["status"] == "error"
        or result["ai_result"]["status"] != "success"
    )
    result["scan_status"] = "partial" if failed else "complete"
    result["duration_ms"] = round((perf_counter() - started) * 1000)

    return result
