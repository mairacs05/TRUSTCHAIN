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


def analyze_shadow_ai(filename, metadata, policy=None, text=""):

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
            "make", "model", "application",
            "description", "comment", "comments", "keywords"
        }
        person_fields = {"author", "artist", "last_modified_by"}

        metadata_text = " ".join(
            str(value)
            for key, value in metadata.items()
            if key.lower() in tool_fields and value
        )

        # "Claude" or "Gemini" can be a real person or a normal word, so
        # in name fields only unmistakable tool names count.
        person_text = " ".join(
            str(value)
            for key, value in metadata.items()
            if key.lower() in person_fields and value
        )
        ambiguous = set(policy.get("ambiguous_names", []))

        def tool_matches(tools):
            return list(dict.fromkeys(
                find_matches(metadata_text, tools)
                + find_matches(person_text, [
                    tool for tool in tools if tool not in ambiguous
                ])
            ))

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

            matches = tool_matches(policy["ai_tools"])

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

            matches = tool_matches(policy["restricted_tools"])

            add_flag(
                "SA-003",
                "Restricted tool reference",
                matches,
                "medium",
                "Metadata references a tool restricted "
                "under the configured demonstration policy."
            )

        if enabled.get("SA-004", False):

            tool = metadata.get("ai_generator")

            add_flag(
                "SA-004",
                "AI generation settings",
                [tool] if tool else [],
                "medium",
                "The image still contains the settings an AI "
                "generator used to make it."
            )

        if enabled.get("SA-005", False):

            declared = metadata.get("declared_source")

            add_flag(
                "SA-005",
                "AI declaration",
                [declared] if declared else [],
                "medium",
                "The file's own metadata declares that AI was "
                "used to create or edit it."
            )

        if enabled.get("SA-006", False):

            lowered = (text or "").lower().replace("\u2019", "'")

            add_flag(
                "SA-006",
                "Chatbot leftovers",
                [
                    phrase
                    for phrase in policy.get("chat_leftovers", [])
                    if phrase in lowered
                ],
                "medium",
                "The text contains phrases that AI chatbots "
                "leave behind when an answer is copied."
            )

        if not metadata_text:
            result["warnings"].append(
                "The file does not say which program made it."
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
