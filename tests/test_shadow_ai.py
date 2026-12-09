from core.shadow_ai import analyze_shadow_ai, load_policy


def test_ai_metadata():
    result = analyze_shadow_ai(
        "image.png", {"Software": "OpenAI"}
    )
    assert result["status"] == "success"
    assert any(
        f["rule_id"] == "SA-001"
        for f in result["flags"]
    )


def test_filename_indicator():
    result = analyze_shadow_ai(
        "ai_generated_image.png", {}
    )
    flag = next(
        f for f in result["flags"]
        if f["rule_id"] == "SA-002"
    )
    assert flag["matched_indicators"] == ["ai-generated"]


def test_restricted_tool():
    result = analyze_shadow_ai(
        "image.png", {"Software": "Midjourney"}
    )
    assert any(
        f["rule_id"] == "SA-003"
        for f in result["flags"]
    )


def test_normal_file():
    result = analyze_shadow_ai(
        "assignment.pdf",
        {"creator": "Microsoft Word"}
    )
    assert result["status"] == "success"
    assert result["flags"] == []


def test_missing_metadata():
    result = analyze_shadow_ai("sample.png", {})
    assert result["flags"] == []
    assert len(result["warnings"]) > 0


def test_disabled_rule():
    policy = load_policy()
    policy["enabled_rules"]["SA-003"] = False

    result = analyze_shadow_ai(
        "image.png",
        {"Software": "Midjourney"},
        policy
    )

    assert not any(
        f["rule_id"] == "SA-003"
        for f in result["flags"]
    )


def test_case_insensitive_matching():
    result = analyze_shadow_ai(
        "image.png", {"Software": "MIDJOURNEY"}
    )
    assert len(result["flags"]) == 2


def test_invalid_policy():
    result = analyze_shadow_ai(
        "image.png", {}, {}
    )
    assert result["status"] == "error"