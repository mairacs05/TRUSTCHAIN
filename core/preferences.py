from pathlib import Path
from copy import deepcopy

from core.validation import ALLOWED_EXTENSIONS
from core.shadow_ai import load_policy


DEFAULT_PREFERENCES = {
    "formats": sorted(ALLOWED_EXTENSIONS),
    "sensitivity": "standard",
    "rules": [f"SA-00{number}" for number in range(1, 7)],
    "report_format": "json"
}

VALID_RULES = set(DEFAULT_PREFERENCES["rules"])


def normalize_preferences(preferences=None):

    if preferences is None:
        return deepcopy(DEFAULT_PREFERENCES)

    if not isinstance(preferences, dict):
        raise ValueError("Invalid scan preferences.")

    formats = preferences.get(
        "formats",
        DEFAULT_PREFERENCES["formats"]
    )

    if (
        not isinstance(formats, list)
        or not formats
        or not all(isinstance(f, str) for f in formats)
        or not set(formats).issubset(ALLOWED_EXTENSIONS)
    ):
        raise ValueError("Invalid file format selection.")

    sensitivity = preferences.get(
        "sensitivity", "standard"
    )

    if sensitivity not in ("low", "standard", "custom"):
        raise ValueError("Invalid sensitivity level.")

    if sensitivity == "low":
        rules = ["SA-003"]

    elif sensitivity == "standard":
        rules = sorted(VALID_RULES)

    else:
        rules = preferences.get("rules", [])

        if (
            not isinstance(rules, list)
            or not rules
            or not all(isinstance(r, str) for r in rules)
            or not set(rules).issubset(VALID_RULES)
        ):
            raise ValueError("Invalid policy rule selection.")

    report_format = preferences.get(
        "report_format", "json"
    )

    if report_format != "json":
        raise ValueError(
            "Requested report format is unavailable."
        )

    return {
        "formats": sorted(set(formats)),
        "sensitivity": sensitivity,
        "rules": sorted(set(rules)),
        "report_format": report_format
    }


def is_format_selected(filename, preferences):

    extension = Path(filename).suffix.lower()

    return extension in preferences["formats"]


def build_scan_policy(preferences):

    policy = deepcopy(load_policy())

    selected_rules = set(preferences["rules"])

    policy["enabled_rules"] = {
        rule: bool(enabled and rule in selected_rules)
        for rule, enabled in
        policy["enabled_rules"].items()
    }

    return policy
