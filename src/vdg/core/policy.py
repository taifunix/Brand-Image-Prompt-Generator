from __future__ import annotations

from dataclasses import dataclass
from typing import Any


WEIGHTS = {"post_thesis_accuracy": 30, "graphical_not_textual": 20, "immediate_readability": 15, "single_semantic_cluster": 10, "meaningful_navigator_role": 8, "functional_helper_match": 5, "subordinate_background": 5, "brand_identity": 5, "novelty": 2}
_ROUTE_SWITCH_MARKERS = ("railway switch", "rail switch", "track switch", "manual switch", "lever", "railway", "rail tracks")


@dataclass(frozen=True)
class GateResult:
    passed: bool
    failures: tuple[str, ...]


def normalize_score_scale(candidate: dict[str, Any]) -> dict[str, int]:
    """Accept a declared weighted score or transparently normalize 0–5 LLM ratings."""
    scores = candidate.get("scores", {})
    if scores and all(isinstance(value, int) and 0 <= value <= 5 for value in scores.values()):
        return {name: round(int(scores.get(name, 0)) / 5 * weight) for name, weight in WEIGHTS.items()}
    return {name: min(max(int(scores.get(name, 0)), 0), weight) for name, weight in WEIGHTS.items()}


def evaluate_hard_gates(candidate: dict[str, Any]) -> GateResult:
    helper = candidate.get("helper")
    helper_functional = helper is None or candidate.get("helper_functional", True)
    checks = {
        "G01_ONE_VISUAL_THESIS": bool(candidate.get("visual_thesis")),
        "G02_NO_LINE_BY_LINE": not candidate.get("line_by_line_translation", False),
        "G03_COMMUNICATION_IMAGE": candidate.get("output_class", "COMMUNICATION_IMAGE") == "COMMUNICATION_IMAGE",
        "G04_ONE_SEMANTIC_CLUSTER": bool(candidate.get("support_cluster")),
        "G05_ACTIVE_CHARACTER_ROLE": bool(candidate.get("primary_action")) and candidate.get("navigator_active", True),
        "G06_GRAPHICS_CARRY_MEANING": candidate.get("text_mode", "NONE") != "POSTER",
        "G07_BACKGROUND_SUBORDINATE": candidate.get("background_level", "LEVEL_0") != "LEVEL_3",
        "G08_NO_REDUNDANT_EXPLANATION": not candidate.get("redundant_explanation", False),
        "G09_FUNCTIONAL_HELPER": helper in {None, "AI_SPARK", "WALLET_BOT", "ANALYST", "GUARDIAN", "HYPE_BOT"} and helper_functional,
        "G10_MOBILE_FIRST": bool(candidate.get("focal_point")),
        "G11_FACTUAL_SAFETY": not candidate.get("invented_claims", False),
        "G12_APPROVED_ASSETS_ONLY": not candidate.get("unapproved_assets", False),
        "G13_INTENTIONAL_FRAMING": candidate.get("framing_mode") in {"WHOLE_FIGURE_SAFE", "WAIST_UP_SAFE"},
    }
    failures = tuple(key for key, passed in checks.items() if not passed)
    return GateResult(not failures, failures)


def score_candidate(candidate: dict[str, Any]) -> int:
    return sum(normalize_score_scale(candidate).values())


def is_passing_score(candidate: dict[str, Any]) -> bool:
    scores = normalize_score_scale(candidate)
    return score_candidate(candidate) >= 82 and int(scores.get("post_thesis_accuracy", 0)) >= 24 and int(scores.get("graphical_not_textual", 0)) >= 16 and int(scores.get("immediate_readability", 0)) >= 12


def select_winner(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    eligible = [candidate for candidate in candidates if evaluate_hard_gates(candidate).passed and is_passing_score(candidate)]
    if not eligible:
        return None
    def tie_break_key(item: dict[str, Any]) -> tuple[Any, ...]:
        return (
            -score_candidate(item),
            len(item.get("text_plan", {}).get("labels", [])),
            int(item.get("entity_count", 1)),
            len(item.get("asset_plan", [])),
            -int(item.get("primary_action_strength", 0)),
            0 if item.get("aspect_ratio", "4:5") == "4:5" else 1,
            0 if item.get("background_level", "LEVEL_0") in {"LEVEL_0", "LEVEL_1"} else 1,
            item.get("candidate_id", "Z"),
        )
    return sorted(eligible, key=tie_break_key)[0]


def validate_candidate_set(candidates: list[dict[str, Any]], visual_grammar: str) -> tuple[str, ...]:
    """Reject a collapsed candidate set before hard-gate scoring.

    Route-switch imagery is a literal grammar-specific device, not a default
    explanation metaphor. It is therefore blocked unless semantic analysis
    explicitly selected ROUTE.
    """
    failures: list[str] = []
    families = [str(candidate.get("concept_family", "")).strip().upper() for candidate in candidates]
    if len(families) != len(set(families)) or any(not family for family in families):
        failures.append("CANDIDATE_SET_DUPLICATE_CONCEPT_FAMILY")
    if visual_grammar != "ROUTE":
        for candidate in candidates:
            text = " ".join(str(candidate.get(field, "")) for field in ("central_metaphor", "primary_action", "support_cluster", "focal_point", "semantic_subject")).lower()
            if any(marker in text for marker in _ROUTE_SWITCH_MARKERS):
                failures.append(f"CANDIDATE_{candidate.get('candidate_id', 'UNKNOWN')}_UNJUSTIFIED_ROUTE_SWITCH_CLICHE")
    return tuple(failures)
