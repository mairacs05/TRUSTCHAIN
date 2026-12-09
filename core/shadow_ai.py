import json
import re
from pathlib import Path


POLICY_PATH = (
    Path(__file__).resolve().parent.parent
    / "config"
    / "policy.json"
)


def load_policy():
    with POLICY_PATH.open(
        "r", encoding="utf-8-sig"
    ) as file:
        return json.load(file)


def find_matches(text, keywords):
    return list(dict.fromkeys(
        keyword for keyword in keywords
        if re.search(
            r"(?<!\w)" + re.escape(keyword) + r"(?!\w)",
            text,
            re.IGNORECASE
        )
    ))


def analyze_shadow_ai(filename, metadata, policy=None):

    result = {
        "status": "not_assessed",
        "policy_version": None,
        "flags": [],
        "warnings": []
    }

    try:
        if policy is None:
            policy = load_policy()

        result["policy_version"] = policy["policy_version"]
        enabled = policy["enabled_rules"]

        tool_fields = {
            "software", "creator", "producer",
            "make", "model"
        }

        metadata_text = " ".join(
            str(value)
            for key, value in metadata.items()
            if key.lower() in tool_fields
        )

        def add_flag(rule_id, category, matches,
                     severity, reason):

            if matches:
                result["flags"].append({
                    "rule_id": rule_id,
                    "category": category,
                    "severity": severity,
                    "matched_indicators": matches,
                    "reason": reason
                })

        if enabled.get("SA-001", False):

            matches = find_matches(
                metadata_text,
                policy["ai_tools"]
            )

            add_flag(
                "SA-001",
                "AI tool metadata",
                matches,
                "low",
                "Metadata contains AI tool references."
            )

        if enabled.get("SA-002", False):

            normalized_name = (
                Path(filename).stem.lower()
                .replace("_", "-")
            )

            matches = find_matches(
                normalized_name,
                [
                    item.replace("_", "-")
                    for item in policy["filename_indicators"]
                ]
            )

            add_flag(
                "SA-002",
                "Filename indicator",
                matches,
                "low",
                "Filename contains AI-related indicators."
            )

        if enabled.get("SA-003", False):

            matches = find_matches(
                metadata_text,
                policy["restricted_tools"]
            )

            add_flag(
                "SA-003",
                "Restricted tool reference",
                matches,
                "medium",
                "Metadata references a tool restricted "
                "under the configured demonstration policy."
            )

        if not metadata_text:
            result["warnings"].append(
                "Tool-related metadata is unavailable."
            )

        result["status"] = "success"

    except Exception as error:

        result["status"] = "error"
        result["flags"] = []
        result["warnings"].append(
            f"Policy assessment failed: "
            f"{type(error).__name__}"
        )

    return result