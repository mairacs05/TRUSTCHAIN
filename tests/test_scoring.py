from core.schema import create_audit_result
from core.trust_scoring import calculate_trust_score


def make(c2pa="absent", trusted=False, ai=None, label=None, flags=(),
         integrity="not_assessed", declares_ai=False):
    result = create_audit_result("file.jpg")
    result["c2pa_result"] = {
        "status": c2pa, "signer_trusted": trusted,
        "declares_ai": declares_ai, "reason": "reason"}
    result["ai_result"].update({"ai_likelihood": ai, "label": label})
    result["integrity_result"]["status"] = integrity
    result["rule_status"] = "success"
    result["rule_flags"] = [
        {"rule_id": rule, "severity": severity, "reason": "reason"}
        for rule, severity in flags]
    return calculate_trust_score(result)


def test_formula():
    # (0.45 * 1 + 0.30 * 0.9 + 0.25 * 1) / 1
    result = make("valid", True, 0.1, "likely_not_ai")
    assert result["score"] == 97
    assert result["verdict"] == "Verified"


def test_missing_evidence_is_not_zero():
    result = make(ai=0.5, label="unclear")
    # (0.30 * 0.5 + 0.25 * 1) / 0.55 = 73, limited to 70
    assert result["score"] == 70
    assert "origin" in result["coverage"]["missing"]


def test_too_little_evidence_gives_no_score():
    result = make()
    assert result["score"] is None
    assert result["verdict"] == "Insufficient evidence"


def test_broken_signature_limits_the_score():
    result = make("invalid", ai=0.0, label="likely_not_ai")
    assert result["score"] <= 20
    assert result["verdict"] == "Suspicious"


def test_hash_mismatch_is_suspicious():
    result = make("valid", True, 0.0, "likely_not_ai",
                  integrity="mismatch")
    assert result["verdict"] == "Suspicious"


def test_hash_match_can_verify_an_unsigned_file():
    result = make(ai=0.1, label="likely_not_ai", integrity="match")
    assert result["verdict"] == "Verified"


def test_trusted_signature_does_not_hide_declared_ai():
    result = make("valid", True, 0.1, "likely_not_ai", declares_ai=True)
    assert result["ai_origin"] == "declared_ai"
    assert result["verdict"] == "Needs review"


def test_unsigned_never_beats_signed():
    signed = make("valid", False, 0.2, "likely_not_ai")["score"]
    unsigned = make(ai=0.2, label="likely_not_ai")["score"]
    assert unsigned < signed


def test_ai_alone_is_not_suspicious():
    assert make(ai=0.99, label="likely_ai")["verdict"] == "Needs review"


def test_two_ai_signals_are_suspicious():
    result = make(ai=0.99, label="likely_ai", flags=[("SA-006", "medium")])
    assert result["verdict"] == "Suspicious"


def test_strong_trace_without_score_needs_review():
    result = make(flags=[("SA-003", "medium")])
    assert result["score"] is None
    assert result["verdict"] == "Needs review"


def test_banned_tool_and_ai_content_are_suspicious():
    result = make(ai=0.98, label="likely_ai",
                  flags=[("SA-001", "low"), ("SA-003", "medium")])
    assert result["verdict"] == "Suspicious"


def test_open_declaration_is_not_suspicious():
    result = make(ai=0.98, label="likely_ai", flags=[("SA-005", "medium")])
    assert result["verdict"] == "Needs review"
    assert result["ai_origin"] == "declared_ai"


def test_banned_tool_alone_counts_as_ai_trace():
    assert make(flags=[("SA-003", "medium")])["ai_origin"] == "ai_traces"
