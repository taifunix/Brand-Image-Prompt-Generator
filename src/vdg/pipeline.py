from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vdg.adapters.files import write_trace
from vdg.core.assets import AssetResolutionError, resolve_asset_manifest
from vdg.core.card_qa import validate_card
from vdg.core.policy import evaluate_hard_gates, normalize_score_scale, score_candidate, select_winner, validate_candidate_set
from vdg.core.router import RequestClass, RequestRoute, route_request
from vdg.core.series import candidate_repeats_series, load_series_state
from vdg.handoff.card import compile_card
from vdg.profiles.loader import BrandProfile, ProfileError, load_project_pack, normalize_project_id


class CompilationError(ValueError):
    """A safe, operator-facing compilation failure."""


@dataclass(frozen=True)
class CompilationResult:
    card: str
    trace_path: Path
    route: RequestRoute


def _route_for_job(post_text: str, integration_mode: str | None, project_id: str | None) -> RequestRoute:
    parsed = route_request(post_text)
    if integration_mode is None and project_id is None:
        return parsed
    if integration_mode is None or project_id is None:
        raise CompilationError("visual_integration_mode and visual_project_id must either both be set or both be NULL")
    if integration_mode not in {"SPONSORED", "SPONSORED_SERIES"}:
        raise CompilationError(f"Unknown visual_integration_mode: {integration_mode}")
    return RequestRoute(RequestClass.IMAGE_CREATE, integration_mode, normalize_project_id(project_id), parsed.clean_post_text)


def compile_post(
    profile: BrandProfile,
    raw_post: str,
    llm: Any,
    runs_root: Path,
    project_override: str | None = None,
    integration_mode: str | None = None,
    visual_project_id: str | None = None,
) -> CompilationResult:
    """Run the shared VDG pipeline and retain an auditable local trace."""
    route = _route_for_job(raw_post, integration_mode, visual_project_id)
    if project_override and route.project_id and normalize_project_id(project_override) != route.project_id:
        raise CompilationError("project argument does not match Project: marker")
    effective_project = route.project_id or (normalize_project_id(project_override) if project_override else None)
    if route.integration_mode != "ORGANIC" and not effective_project:
        raise CompilationError("Sponsored runs require a visual project identifier")
    project_pack = load_project_pack(profile, effective_project) if effective_project else None
    series_state_path = project_pack.root / "series-state.json" if project_pack else None
    series_state = load_series_state(series_state_path, effective_project, project_pack.brief["default_visual_bridge"]) if route.integration_mode == "SPONSORED_SERIES" and project_pack and series_state_path else None
    analysis = llm.analyze(route.clean_post_text)
    approved_asset_ids = [asset["asset_id"] for asset in profile.config.get("canonical_assets", [])]
    if project_pack:
        approved_asset_ids.extend(project_pack.assets)
    candidates = llm.candidates({**analysis, "approved_asset_ids": approved_asset_ids})
    if len(candidates) != 3:
        raise CompilationError("LLM must return exactly three candidates")
    candidate_set_failures = validate_candidate_set(candidates, str(analysis.get("visual_grammar", "")))
    if candidate_set_failures:
        write_trace(runs_root, {"status": "NO_VALID_CONCEPT", "route": {"request_class": route.request_class, "integration_mode": route.integration_mode, "project_id": effective_project}, "analysis": analysis, "candidates": candidates, "diagnostics": {"candidate_set_failures": candidate_set_failures}})
        raise CompilationError("NO_VALID_CONCEPT: " + ", ".join(candidate_set_failures))
    for candidate in candidates:
        candidate["scores"] = normalize_score_scale(candidate)
    if series_state is not None:
        candidates = [candidate for candidate in candidates if not candidate_repeats_series(series_state, candidate)]
    winner = select_winner(candidates)
    if winner is None:
        write_trace(runs_root, {"status": "NO_VALID_CONCEPT", "route": {"request_class": route.request_class, "integration_mode": route.integration_mode, "project_id": effective_project}, "analysis": analysis, "candidates": candidates, "diagnostics": [{"candidate_id": candidate.get("candidate_id"), "hard_gates": {"passed": evaluate_hard_gates(candidate).passed, "failures": evaluate_hard_gates(candidate).failures}, "score": score_candidate(candidate)} for candidate in candidates]})
        raise CompilationError("NO_VALID_CONCEPT: no candidate passed gates and score thresholds")
    if project_pack and not winner.get("asset_plan"):
        winner["asset_plan"] = list(project_pack.brief["core_visual_assets"][:1])
    manifest = resolve_asset_manifest(profile, winner, project_pack)
    card = compile_card(profile, winner, manifest, project_pack.project_id if project_pack else None)
    review = llm.review_card(card, winner)
    deterministic_qa = validate_card(card, raw_post)
    if review.get("status") != "PASS" or not deterministic_qa.passed:
        raise CompilationError(f"CARD_REPAIR_REQUIRED: {review.get('issues', [])}")
    trace_path = write_trace(runs_root, {"route": {"request_class": route.request_class, "integration_mode": route.integration_mode, "project_id": effective_project}, "analysis": analysis, "candidates": candidates, "winner": winner, "frozen_decision": winner, "asset_manifest": manifest, "series_state_considered": series_state, "card_qa": {"passed": deterministic_qa.passed, "issues": deterministic_qa.issues}})
    return CompilationResult(card, trace_path, route)


__all__ = ["CompilationError", "CompilationResult", "compile_post"]
