
from collections import defaultdict
from datetime import datetime, timezone
from uuid import uuid4

from core.pipeline import audit_file
from core.preferences import normalize_preferences


def audit_batch(files, rejected=None, warnings=None, preferences=None):

    preferences = normalize_preferences(preferences)
    results = []
    hash_groups = defaultdict(list)

    rejected = list(rejected or [])
    warnings = list(warnings or [])

    for item in files:

        filename = item["filename"]

        try:
            result = audit_file(
                filename,
                item["data"],
                item.get("expected_hash"), preferences
            )

            results.append(result)

            if result.get("scan_status") == "rejected":
                continue

            sha256 = result.get("sha256")

            if sha256:
                hash_groups[sha256].append({
                    "file_id": result["file_id"],
                    "filename": filename
                })

        except Exception as error:

            rejected.append({
                "filename": filename,
                "reason": (
                    f"Audit failed: {type(error).__name__}"
                )
            })

    duplicates = [
        {
            "sha256": sha256,
            "count": len(items),
            "files": items
        }
        for sha256, items in hash_groups.items()
        if len(items) > 1
    ]

    rejected_count = len(rejected) + sum(
        r.get("scan_status") == "rejected"
        for r in results
    )

    accepted_count = sum(
        r.get("scan_status") != "rejected"
        for r in results
    )

    flagged_count = sum(
        bool(r.get("rule_flags"))
        for r in results
    )

    mismatch_count = sum(
        r.get("integrity_result", {}).get("status")
        == "mismatch"
        for r in results
    )

    partial_count = sum(
        r.get("scan_status") == "partial"
        for r in results
    )

    if accepted_count == 0:
        status = "rejected"

    elif rejected_count or partial_count or warnings:
        status = "partial"

    else:
        status = "success"

    return {
        "batch_id": str(uuid4()),
        "scan_preferences": preferences,

        "scan_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "status": status,

        "summary": {
            "total_files": len(results) + len(rejected),
            "accepted_files": accepted_count,
            "rejected_files": rejected_count,
            "partial_files": partial_count,
            "flagged_files": flagged_count,
            "integrity_mismatches": mismatch_count,
            "duplicate_groups": len(duplicates),
            "duplicate_copies": sum(
                group["count"] - 1
                for group in duplicates
            )
        },

        "results": results,
        "duplicates": duplicates,
        "rejected": rejected,
        "warnings": warnings
    }
