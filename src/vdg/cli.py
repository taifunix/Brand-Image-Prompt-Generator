from __future__ import annotations

import os
import json
from datetime import UTC, datetime
from pathlib import Path

import typer

from vdg.adapters.codex_cli import CodexCliAdapter, CodexCliError
from vdg.adapters.files import write_trace
from vdg.adapters.llm import CodexWorkflowLlm, FixtureLlm
from vdg.core.card_qa import validate_card
from vdg.core.edit import EditConstraintError, compile_edit_packet
from vdg.core.assets import AssetResolutionError, resolve_asset_manifest
from vdg.core.series import candidate_repeats_series, load_series_state, update_series_state, write_series_state
from vdg.core.policy import evaluate_hard_gates, normalize_score_scale, score_candidate, select_winner
from vdg.core.router import route_request
from vdg.handoff.card import compile_card, write_card
from vdg.profiles.loader import ProfileError, load_profile, load_project_pack, normalize_project_id

app = typer.Typer(no_args_is_help=True)


def _llm(work_dir: Path):
    if os.environ.get("VDG_FIXTURE_LLM") == "1":
        return FixtureLlm()
    return CodexWorkflowLlm(CodexCliAdapter(work_dir=work_dir))


@app.command("compile")
def compile_command(
    brand: str = typer.Option(..., "--brand"),
    post_file: Path = typer.Option(..., "--post-file", exists=True, readable=True),
    output: Path = typer.Option(..., "--output"),
    profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root"),
    project: str | None = typer.Option(None, "--project"),
    runs_root: Path = typer.Option(Path("runs"), "--runs-root"),
) -> None:
    """Compile a validated Decision Card from a publication-ready post."""
    try:
        profile = load_profile(profiles_root, brand)
        llm = _llm(output.parent / ".codex-tmp")
        raw_post = post_file.read_text(encoding="utf-8")
        route = route_request(raw_post)
        if project and route.project_id and normalize_project_id(project) != route.project_id:
            raise typer.BadParameter("project argument does not match Project: marker")
        effective_project = route.project_id or (normalize_project_id(project) if project else None)
        if route.integration_mode != "ORGANIC" and not effective_project:
            raise typer.BadParameter("Sponsored runs require Project: <name> or --project")
        project_pack = load_project_pack(profile, effective_project) if effective_project else None
        series_state_path = project_pack.root / "series-state.json" if project_pack else None
        series_state = load_series_state(series_state_path, effective_project, project_pack.brief["default_visual_bridge"]) if route.integration_mode == "SPONSORED_SERIES" and project_pack and series_state_path else None
        analysis = llm.analyze(route.clean_post_text)
        approved_asset_ids = [asset["asset_id"] for asset in profile.config.get("canonical_assets", [])]
        if project_pack:
            approved_asset_ids.extend(project_pack.assets)
        candidate_context = {**analysis, "approved_asset_ids": approved_asset_ids}
        candidates = llm.candidates(candidate_context)
        if len(candidates) != 3:
            raise typer.BadParameter("LLM must return exactly three candidates")
        for candidate in candidates:
            candidate["scores"] = normalize_score_scale(candidate)
        if series_state is not None:
            candidates = [candidate for candidate in candidates if not candidate_repeats_series(series_state, candidate)]
        winner = select_winner(candidates)
        if winner is None:
            write_trace(runs_root, {"status": "NO_VALID_CONCEPT", "route": {"request_class": route.request_class, "integration_mode": route.integration_mode, "project_id": effective_project}, "analysis": analysis, "candidates": candidates, "diagnostics": [{"candidate_id": candidate.get("candidate_id"), "hard_gates": {"passed": evaluate_hard_gates(candidate).passed, "failures": evaluate_hard_gates(candidate).failures}, "score": score_candidate(candidate)} for candidate in candidates]})
            raise typer.BadParameter("NO_VALID_CONCEPT: no candidate passed gates and score thresholds")
        if project_pack and not winner.get("asset_plan"):
            winner["asset_plan"] = list(project_pack.brief["core_visual_assets"][:1])
        manifest = resolve_asset_manifest(profile, winner, project_pack)
        card = compile_card(profile, winner, manifest, project_pack.project_id if project_pack else None)
        review = llm.review_card(card, winner)
        deterministic_qa = validate_card(card, raw_post)
        if review.get("status") != "PASS" or not deterministic_qa.passed:
            raise typer.BadParameter(f"CARD_REPAIR_REQUIRED: {review.get('issues', [])}")
        write_card(output, card)
        trace_path = write_trace(runs_root, {"route": {"request_class": route.request_class, "integration_mode": route.integration_mode, "project_id": effective_project}, "analysis": analysis, "candidates": candidates, "winner": winner, "frozen_decision": winner, "asset_manifest": manifest, "series_state_considered": series_state, "card_qa": {"passed": deterministic_qa.passed, "issues": deterministic_qa.issues}})
        typer.echo(f"DECISION_CARD_READY: {output} (run: {trace_path.parent})")
    except (ProfileError, AssetResolutionError) as error:
        raise typer.BadParameter(str(error)) from error
    except CodexCliError as error:
        raise typer.BadParameter(f"PROVIDER_UNAVAILABLE: {error}") from error


@app.command("validate-profile")
def validate_profile(brand: str = typer.Option(..., "--brand"), profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root")) -> None:
    profile = load_profile(profiles_root, brand)
    typer.echo(f"PROFILE_VALID: {profile.global_brand_id}")


@app.command("compile-edit")
def compile_edit_command(
    source_image: Path = typer.Option(..., "--source-image"),
    change: list[str] = typer.Option(..., "--change"),
    preserve: list[str] = typer.Option([], "--preserve"),
    forbidden: list[str] = typer.Option([], "--forbidden"),
    output: Path = typer.Option(..., "--output"),
) -> None:
    """Prepare a local IMAGE_EDIT packet without recompiling the concept."""
    try:
        packet = compile_edit_packet(str(source_image), change, preserve, forbidden)
    except EditConstraintError as error:
        raise typer.BadParameter(str(error)) from error
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(packet, indent=2), encoding="utf-8")
    typer.echo(f"IMAGE_EDIT_PACKET_READY: {output}")


@app.command("record-feedback")
def record_feedback(
    run: str = typer.Option(..., "--run"),
    verdict: str = typer.Option(..., "--verdict"),
    note: str = typer.Option("", "--note"),
    image_path: Path | None = typer.Option(None, "--image-path"),
    feedback_root: Path = typer.Option(Path("feedback"), "--feedback-root"),
    series_state: Path | None = typer.Option(None, "--series-state"),
) -> None:
    """Store manual image acceptance or rejection as calibration data only."""
    if verdict not in {"IMAGE_ACCEPTED", "IMAGE_REJECTED"}:
        raise typer.BadParameter("verdict must be IMAGE_ACCEPTED or IMAGE_REJECTED")
    feedback_root.mkdir(parents=True, exist_ok=True)
    record = {"run_id": run, "verdict": verdict, "note": note, "image_path": str(image_path) if image_path else None, "recorded_at": datetime.now(UTC).isoformat()}
    path = feedback_root / f"{run}.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    if verdict == "IMAGE_ACCEPTED" and series_state is not None:
        trace_path = Path(run) / "trace.json"
        if not trace_path.exists():
            raise typer.BadParameter("series-state update requires --run to be a run directory containing trace.json")
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
        route = trace.get("route", {})
        if route.get("integration_mode") != "SPONSORED_SERIES" or not route.get("project_id"):
            raise typer.BadParameter("series-state can only be updated from a SPONSORED_SERIES run")
        winner = trace.get("winner", {})
        state = load_series_state(series_state, route["project_id"], "approved recurring bridge")
        state = update_series_state(state, {"micro_story_type": str(winner.get("central_metaphor", "approved concept")), "composition_signature": str(winner.get("focal_point", "approved focal point")), "primary_action": str(winner.get("primary_action", "approved action"))})
        write_series_state(series_state, state)
    typer.echo(f"FEEDBACK_RECORDED: {path}")


if __name__ == "__main__":
    app()
