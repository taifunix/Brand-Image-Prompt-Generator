from __future__ import annotations

from vdg.core.policy import evaluate_hard_gates, normalize_score_scale, select_winner, validate_candidate_set


def _candidate(candidate_id: str = "C1") -> dict[str, object]:
    return {
        "candidate_id": candidate_id, "visual_thesis": "The viewer should instantly understand that a clear route helps.",
        "output_class": "COMMUNICATION_IMAGE", "support_cluster": ["route"], "primary_action": "points along a route",
        "text_mode": "NONE", "background_level": "LEVEL_0", "helper": None, "focal_point": "Navigator hand and route",
        "invented_claims": False, "unapproved_assets": False, "line_by_line_translation": False,
        "redundant_explanation": False, "independent_explanatory_structures": 1, "navigator_active": True,
        "text_plan": {"labels": []}, "asset_plan": [], "entity_count": 1, "aspect_ratio": "4:5",
        "framing_mode": "WHOLE_FIGURE_SAFE",
        "primary_action_strength": 3, "scores": {"post_thesis_accuracy": 27, "graphical_not_textual": 18,
        "immediate_readability": 13, "single_semantic_cluster": 9, "meaningful_navigator_role": 7,
        "functional_helper_match": 5, "subordinate_background": 5, "brand_identity": 5, "novelty": 2},
    }


def test_all_hard_gates_are_reported_by_code() -> None:
    candidate = _candidate()
    candidate.update({"line_by_line_translation": True, "redundant_explanation": True})
    result = evaluate_hard_gates(candidate)
    assert not result.passed
    assert {"G02_NO_LINE_BY_LINE", "G08_NO_REDUNDANT_EXPLANATION"} <= set(result.failures)


def test_tie_breaker_prefers_less_text_then_entities_then_assets_then_action() -> None:
    first = _candidate("C1")
    second = _candidate("C2")
    second["text_plan"] = {"labels": ["one"]}
    assert select_winner([second, first])["candidate_id"] == "C1"
    first["text_plan"] = {"labels": ["one"]}
    second["entity_count"] = 2
    assert select_winner([second, first])["candidate_id"] == "C1"


def test_five_point_llm_ratings_are_normalized_to_official_weights() -> None:
    candidate = _candidate()
    candidate["scores"] = {name: 5 for name in candidate["scores"]}
    normalized = normalize_score_scale(candidate)
    assert normalized["post_thesis_accuracy"] == 30
    assert normalized["graphical_not_textual"] == 20


def test_candidate_set_rejects_repeated_concept_families() -> None:
    candidates = [_candidate("A"), _candidate("B"), _candidate("C")]
    for candidate in candidates:
        candidate["concept_family"] = "ROUTE_SWITCH"

    failures = validate_candidate_set(candidates, "OBJECT_METAPHOR")

    assert "CANDIDATE_SET_DUPLICATE_CONCEPT_FAMILY" in failures


def test_candidate_set_rejects_route_switch_cliche_without_route_grammar() -> None:
    candidates = [_candidate("A"), _candidate("B"), _candidate("C")]
    for index, candidate in enumerate(candidates):
        candidate["concept_family"] = ["OBJECT_REVEAL", "FILTER", "BALANCE"][index]
    candidates[0]["central_metaphor"] = "Navigator pulls a manual railway switch"

    failures = validate_candidate_set(candidates, "OBJECT_METAPHOR")

    assert "CANDIDATE_A_UNJUSTIFIED_ROUTE_SWITCH_CLICHE" in failures
