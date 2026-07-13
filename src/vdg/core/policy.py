from __future__ import annotations

from dataclasses import dataclass
from typing import Any


WEIGHTS = {"post_thesis_accuracy": 30, "graphical_not_textual": 20, "immediate_readability": 15, "single_semantic_cluster": 10, "meaningful_navigator_role": 8, "functional_helper_match": 5, "subordinate_background": 5, "brand_identity": 5, "novelty": 2}


@dataclass(frozen=True)
class GateResult:
    passed: bool
    failures: tuple[str, ...]


def evaluate_hard_gates(candidate: dict[str, Any]) -> GateResult:
    checks = {
        "G01_ONE_VISUAL_THESIS": bool(candidate.get("visual_thesis")),
        "G03_COMMUNICATION_IMAGE": candidate.get("output_class", "COMMUNICATION_IMAGE") == "COMMUNICATION_IMAGE",
        "G04_ONE_SEMANTIC_CLUSTER": bool(candidate.get("support_cluster")),
        "G05_ACTIVE_CHARACTER_ROLE": bool(candidate.get("primary_action")),
        "G06_GRAPHICS_CARRY_MEANING": candidate.get("text_mode", "NONE") != "POSTER",
        "G07_BACKGROUND_SUBORDINATE": candidate.get("background_level", "LEVEL_0") != "LEVEL_3",
        "G09_FUNCTIONAL_HELPER": candidate.get("helper") in {None, "AI_SPARK", "WALLET_BOT", "ANALYST", "GUARDIAN", "HYPE_BOT"},
        "G10_MOBILE_FIRST": bool(candidate.get("focal_point")),
        "G11_FACTUAL_SAFETY": not candidate.get("invented_claims", False),
        "G12_APPROVED_ASSETS_ONLY": not candidate.get("unapproved_assets", False),
    }
    failures = tuple(key for key, passed in checks.items() if not passed)
    return GateResult(not failures, failures)


def score_candidate(candidate: dict[str, Any]) -> int:
    scores = candidate.get("scores", {})
    return sum(min(int(scores.get(name, 0)), weight) for name, weight in WEIGHTS.items())


def is_passing_score(candidate: dict[str, Any]) -> bool:
    scores = candidate.get("scores", {})
    return score_candidate(candidate) >= 82 and int(scores.get("post_thesis_accuracy", 0)) >= 24 and int(scores.get("graphical_not_textual", 0)) >= 16 and int(scores.get("immediate_readability", 0)) >= 12


def select_winner(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    eligible = [candidate for candidate in candidates if evaluate_hard_gates(candidate).passed and is_passing_score(candidate)]
    if not eligible:
        return None
    return sorted(eligible, key=lambda item: (-score_candidate(item), len(item.get("text_plan", {}).get("labels", [])), len(item.get("asset_plan", [])), item.get("candidate_id", "Z")))[0]
