"""Combine the evidence into one score and an explained verdict.

    score = 100 * sum(weight * value) / sum(weight)

Only checks that actually ran take part. A missing check is reported as
missing and is never counted as zero or as a pass. When less than half of
the total weight is available, no score is given.

Two limits keep the average honest:
  - a broken signature or hash limits the score to 20
  - without any proof of origin the score cannot pass 70
"""

WEIGHTS = {"origin": 0.45, "ai_content": 0.30, "policy": 0.25}
MIN_COVERAGE = 0.50
VERIFIED_SCORE = 75
BROKEN_LIMIT = 20
NO_ORIGIN_LIMIT = 70

PENALTY = {"low": 0.15, "medium": 0.35, "high": 0.60}

NAMES = {
    "origin": "Origin and integrity",
    "ai_content": "AI content",
    "policy": "AI tool traces",
}


def origin_value(result):
    """Digital signature and trusted-hash evidence."""
    c2pa = result["c2pa_result"]
    integrity = result.get("integrity_result", {}).get("status")
    if c2pa["status"] == "invalid" or integrity == "mismatch":
        return 0.0
    if integrity == "match":
        return 1.0
    if c2pa["status"] == "valid":
        return 1.0 if c2pa.get("signer_trusted") else 0.7
    return None


def ai_value(result):
    if result["c2pa_result"].get("declares_ai"):
        return 0.0
    likelihood = result["ai_result"].get("ai_likelihood")
    return None if likelihood is None else 1 - likelihood


def policy_value(result):
    if result["rule_status"] != "success":
        return None
    penalty = sum(
        PENALTY.get(flag["severity"], 0.15)
        for flag in result["rule_flags"])
    return max(0.0, 1 - penalty)


def ai_origin(result):
    """What the evidence says about AI involvement, strongest first."""
    rules = {flag["rule_id"] for flag in result["rule_flags"]}
    if openly_declared(result):
        return "declared_ai"
    if rules & {"SA-001", "SA-003", "SA-004"}:
        return "ai_traces"
    return result["ai_result"].get("label") or "not_assessed"


def openly_declared(result):
    """True when a label in the file states AI use on purpose.

    A tool name or leftover settings are traces, not a statement.
    """
    c2pa = result["c2pa_result"]
    return (c2pa["status"] == "valid" and bool(c2pa.get("declares_ai"))
            or any(flag["rule_id"] == "SA-005"
                   for flag in result["rule_flags"]))


def calculate_trust_score(result: dict) -> dict:
    values = {
        "origin": origin_value(result),
        "ai_content": ai_value(result),
        "policy": policy_value(result),
    }
    available = [key for key, value in values.items() if value is not None]
    coverage = sum(WEIGHTS[key] for key in available)
    score = None
    if coverage >= MIN_COVERAGE - 1e-9:
        score = round(100 * sum(
            WEIGHTS[key] * values[key] for key in available) / coverage)
        if values["origin"] is None:
            score = min(score, NO_ORIGIN_LIMIT)

    c2pa = result["c2pa_result"]
    integrity = result.get("integrity_result", {}).get("status")
    origin = ai_origin(result)
    likely_ai = origin in ("declared_ai", "ai_traces", "likely_ai")
    strong_flag = any(
        flag["severity"] in ("medium", "high")
        for flag in result["rule_flags"])
    reasons, actions = [], []

    if c2pa["status"] == "invalid" or integrity == "mismatch":
        verdict = "Suspicious"
        # Broken integrity must not be averaged away by other checks.
        score = min(
            BROKEN_LIMIT if score is None else score, BROKEN_LIMIT)
        if integrity == "mismatch":
            reasons.append(
                "The file does not match the trusted hash you gave.")
        if c2pa["status"] == "invalid":
            reasons.append(
                "The digital signature is broken: " + c2pa["reason"])
        actions.append(
            "Do not rely on this file. Get the original from its source.")
    elif (result["ai_result"].get("label") == "likely_ai" and strong_flag
          and not openly_declared(result)):
        verdict = "Suspicious"
        reasons.append(
            "Two separate checks point to undeclared AI use.")
        actions.append("Ask the author how the file was made.")
    elif score is None and strong_flag:
        verdict = "Needs review"
        reasons.append(
            "AI tool traces were found, but too few checks could run "
            "to give a score.")
        actions.append(
            "Compare the matched rules with your AI usage policy.")
    elif score is None:
        verdict = "Insufficient evidence"
        reasons.append(
            "Too few checks could run on this file to give a score.")
        actions.append(
            "Ask for the original file or a trusted SHA-256 hash.")
    elif values["origin"] == 1.0 and not likely_ai \
            and score >= VERIFIED_SCORE:
        verdict = "Verified"
        reasons.append(
            "The file matches the trusted hash you gave."
            if integrity == "match" else
            "A trusted signature confirms the file is unchanged.")
        actions.append("No action needed.")
    else:
        verdict = "Needs review"
        if origin == "declared_ai":
            reasons.append("The file itself says AI was used.")
            actions.append(
                "Check whether AI content is allowed for this use.")
        elif origin == "ai_traces":
            reasons.append(
                "An AI tool left its name or settings in the file.")
        elif origin == "likely_ai":
            reasons.append("The content looks AI-generated to the model.")
            actions.append(
                "Ask the author for a draft or source. "
                "The model can be wrong.")
        elif origin == "unclear":
            reasons.append("The AI check could not decide either way.")
        if values["origin"] is None:
            reasons.append("Nothing in the file proves where it came from.")
        elif c2pa["status"] == "valid" and not c2pa.get("signer_trusted"):
            reasons.append(
                "The signature is correct but the signer is unknown.")
        if result["rule_flags"]:
            actions.append(
                "Compare the matched rules with your AI usage policy.")
        if not actions:
            actions.append(
                "If the file matters, confirm it with its source.")

    return {
        "score": score,
        "verdict": verdict,
        "ai_origin": origin,
        "reasons": reasons,
        "actions": actions,
        "coverage": {
            "available": available,
            "missing": [key for key in values if key not in available],
            "ratio": round(coverage, 2),
        },
        "breakdown": [{
            "id": key,
            "name": NAMES[key],
            "weight": WEIGHTS[key],
            "value": None if value is None else round(100 * value),
        } for key, value in values.items()],
    }
